import io
import os
import sys
import threading
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

os.environ["TESTING"] = "1"
os.environ["MONGODB_URI"] = ""

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import app
from models.academic_assessment import AcademicSubject
from models.mongo import User, get_db
from models.study_hub import StudyMaterial
from services.smart_storage import (
    QUOTA_FULL_MESSAGE,
    commit_reservation,
    ensure_default_years,
    get_pool_summary,
    get_teacher_quota_status,
    rebalance_year_allocations,
    reconcile_storage,
    release_reservation,
    reserve_upload_quota,
    return_borrowed_capacity_if_safe,
    update_storage_policy,
)
from services.storage_providers import select_provider_for_upload
from services.studyhub_retention import run_expired_materials_cleanup

MB = 1024 * 1024
PDF_BYTES = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"


class TanxSmartStorageTestCase(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
        self.client = app.test_client()
        self.db = get_db()
        for col in [
            "users", "academic_subjects", "study_materials", "studyhub_retention_logs",
            "storage_policies", "storage_academic_years", "storage_reservations",
            "storage_audit_logs", "storage_teacher_quotas", "storage_providers",
        ]:
            self.db[col].delete_many({})
        User._user_cache.clear()
        User.invalidate_auth_teachers_cache()

        self.admin = User({"name": "Admin", "email": "adm@ss.test", "role": "admin", "is_admin": True, "is_verified": True}).save()
        self.t1 = User({"name": "Teacher 1", "email": "t1@ss.test", "role": "teacher", "is_teacher": True, "is_verified": True}).save()
        self.t2 = User({"name": "Teacher 2", "email": "t2@ss.test", "role": "teacher", "is_teacher": True, "is_verified": True}).save()
        self.subj = AcademicSubject({"name": "DSA", "code": "CS301", "year": "2", "semester": 3, "department": "CSE", "is_active": True}).save()
        ensure_default_years()

    def _login(self, u):
        with self.client.session_transaction() as sess:
            sess["_user_id"] = str(u.id)
            sess["_fresh"] = True

    def _add_material(self, teacher, semester=3, size_bytes=1 * MB, opt_bytes=0, path_suffix="a.pdf", expired=False):
        now = datetime.now(timezone.utc)
        return StudyMaterial({
            "title": f"Mat {path_suffix}",
            "subject_id": self.subj.id,
            "subject_name": "DSA",
            "subject_code": "CS301",
            "semester": semester,
            "material_type": "Notes",
            "file": {
                "original_name": path_suffix,
                "storage_path": f"sem-{semester}/CS301/202612/{path_suffix}",
                "file_type": "pdf",
                "mime_type": "application/pdf",
                "file_size": size_bytes,
                "optimized_file_size": opt_bytes,
                "provider_id": "supabase_primary",
            },
            "uploaded_by": str(teacher.id),
            "uploader_name": teacher.name,
            "is_published": True,
            "created_at": now - timedelta(days=130 if expired else 1),
            "expires_at": now - timedelta(hours=1) if expired else now + timedelta(days=120),
        }).save()

    def test_teacher_quota_40mb_and_10_files_and_delete_permissions(self):
        # 1. Within quota succeeds
        ok, rid = reserve_upload_quota(self.t1, semester=3, expected_bytes=5 * MB)
        self.assertTrue(ok)
        commit_reservation(rid, actual_bytes=5 * MB)

        # 2. Reaching 40 MB combined (original + optimized!) rejects with exact message
        self._add_material(self.t1, semester=3, size_bytes=25 * MB, opt_bytes=10 * MB, path_suffix="big.pdf")
        ok_over, msg_over = reserve_upload_quota(self.t1, semester=3, expected_bytes=6 * MB)
        self.assertFalse(ok_over)
        self.assertEqual(msg_over, QUOTA_FULL_MESSAGE)

        # 3. Reaching 10-file limit rejects even with tiny file
        for i in range(9):
            self._add_material(self.t2, semester=3, size_bytes=100 * 1024, path_suffix=f"f{i}.pdf")
        m10 = self._add_material(self.t2, semester=3, size_bytes=100 * 1024, path_suffix="f9.pdf")
        ok_cnt, msg_cnt = reserve_upload_quota(self.t2, semester=3, expected_bytes=1024)
        self.assertFalse(ok_cnt)
        self.assertEqual(msg_cnt, QUOTA_FULL_MESSAGE)

        # 10. Unauthorized teacher cannot delete another teacher's material
        self._login(self.t1)
        self.assertEqual(self.client.post(f"/studyhub/teacher/materials/{m10.id}/delete", headers={"Accept": "application/json"}).status_code, 403)

        # 9. Owner deletes own material -> file slot & quota released
        self._login(self.t2)
        with patch("routes.studyhub.delete_file", return_value=(True, "")):
            r_del = self.client.post(f"/studyhub/teacher/materials/{m10.id}/delete", headers={"Accept": "application/json"})
            self.assertEqual(r_del.status_code, 200)
        self.assertEqual(get_teacher_quota_status(self.t2)["active_files"], 9)

    def test_year_expansion_borrowing_and_floor_protection(self):
        # Set compact 100 MB pool (15% reserve -> 85 MB usable)
        update_storage_policy({"total_pool_mb": 100, "safety_reserve_pct": 15, "shared_unallocated_target_pct": 15})
        self.db.storage_academic_years.update_one({"year_id": "year_1"}, {"$set": {"allocated_bytes": 10 * MB, "borrowed_bytes": 0, "lent_bytes": 0}})
        self.db.storage_academic_years.update_one({"year_id": "year_2"}, {"$set": {"allocated_bytes": 25 * MB, "borrowed_bytes": 0, "lent_bytes": 0}})
        self.db.storage_academic_years.update_one({"year_id": "year_3"}, {"$set": {"allocated_bytes": 25 * MB, "borrowed_bytes": 0, "lent_bytes": 0}})
        self.db.storage_academic_years.update_one({"year_id": "year_4"}, {"$set": {"allocated_bytes": 25 * MB, "borrowed_bytes": 0, "lent_bytes": 0}})

        # 4 & 5. Year 1 needs 18 MB (only 10 MB allocated, 0 unallocated) -> borrows 8 MB unused from Year 2/3/4
        ok_b, rid_b = reserve_upload_quota(self.t1, semester=1, expected_bytes=18 * MB)
        self.assertTrue(ok_b)
        commit_reservation(rid_b, actual_bytes=18 * MB)
        y1 = self.db.storage_academic_years.find_one({"year_id": "year_1"})
        self.assertGreaterEqual(y1["borrowed_bytes"], 8 * MB)

        # 6. Year 2 uses 24 MB -> rebalance MUST NOT drop Year 2 below 24 MB
        self._add_material(self.t2, semester=3, size_bytes=24 * MB, path_suffix="y2_heavy.pdf")
        rebalance_year_allocations(reason="test", force=True)
        y2 = self.db.storage_academic_years.find_one({"year_id": "year_2"})
        self.assertGreaterEqual(y2["allocated_bytes"], 24 * MB)

        # Returning borrowed capacity when unused works cleanly
        return_borrowed_capacity_if_safe("year_1")
        y1_after = self.db.storage_academic_years.find_one({"year_id": "year_1"})
        self.assertLessEqual(y1_after["borrowed_bytes"], y1["borrowed_bytes"])

    def test_concurrent_uploads_global_exhaustion_and_failed_reservation_release(self):
        # 14. Global usable capacity = 17 MB (20 MB total - 15% reserve = 17 MB)
        update_storage_policy({"total_pool_mb": 20, "safety_reserve_pct": 15, "default_teacher_quota_mb": 40})
        rebalance_year_allocations(reason="tight_pool", force=True)

        # 7. Concurrent uploads of 10 MB each -> at most 1 succeeds (never violates safety reserve!)
        results = []

        def worker(u):
            ok, val = reserve_upload_quota(u, semester=1, expected_bytes=10 * MB)
            results.append((ok, val))

        th1 = threading.Thread(target=worker, args=(self.t1,))
        th2 = threading.Thread(target=worker, args=(self.t2,))
        th1.start()
        th2.start()
        th1.join()
        th2.join()
        successes = [r for r in results if r[0]]
        failures = [r for r in results if not r[0]]
        self.assertEqual(len(successes), 1)
        self.assertEqual(len(failures), 1)

        # 8. Release failed reservation -> capacity becomes available again
        release_reservation(successes[0][1], reason="upload_failed")
        ok_retry, rid_retry = reserve_upload_quota(self.t1, semester=1, expected_bytes=10 * MB)
        self.assertTrue(ok_retry)
        release_reservation(rid_retry, reason="cleanup")

    def test_expiry_failure_retry_provider_unavailable_and_reconciliation(self):
        now = datetime.now(timezone.utc)
        # 11 & 12. Expired material fails delete -> retained; retry succeeds -> deleted & quota released
        em = self._add_material(self.t1, semester=3, size_bytes=3 * MB, opt_bytes=1 * MB, path_suffix="exp.pdf", expired=True)
        with patch("services.studyhub_retention.delete_file", return_value=(False, "HTTP 503 Down")):
            r1 = run_expired_materials_cleanup(now=now)
            self.assertEqual(r1["failed"], 1)
            self.assertIsNotNone(StudyMaterial.get_by_id(em.id))
            self.assertEqual(get_teacher_quota_status(self.t1)["used_bytes"], 4 * MB)

        with patch("services.studyhub_retention.delete_file", return_value=(True, "")):
            r2 = run_expired_materials_cleanup(now=now)
            self.assertEqual(r2["deleted"], 1)
            self.assertIsNone(StudyMaterial.get_by_id(em.id))
            self.assertEqual(get_teacher_quota_status(self.t1)["used_bytes"], 0)

        # 13. Provider becomes unavailable -> fails safely
        with patch("services.storage_providers.StorageProvider.health_check", return_value={"healthy": False}):
            self.assertIsNone(select_provider_for_upload(year_id="year_2", required_bytes=1024, check_health=True))

        # 15. Reconciliation detects missing files & orphaned objects without deleting orphans
        alive = self._add_material(self.t1, semester=3, size_bytes=2048, path_suffix="alive.pdf")
        rep = reconcile_storage(provider_objects={"sem-3/CS301/202612/orphan_x.pdf": 5000})
        self.assertEqual(len(rep["missing_in_storage"]), 1)
        self.assertEqual(len(rep["orphaned_in_storage"]), 1)
        self.assertIsNotNone(StudyMaterial.get_by_id(alive.id))

        # Admin Smart Storage dashboard renders cleanly
        self._login(self.admin)
        self.assertEqual(self.client.get("/admin/studyhub/storage").status_code, 200)

        # Upload endpoint respects reservation lifecycle on failure
        self._login(self.t1)
        with patch("routes.studyhub.upload_file", return_value=(False, "Storage error")):
            up = self.client.post("/studyhub/teacher/upload", data={
                "title": "Fail Upload",
                "subject_id": self.subj.id,
                "semester": "3",
                "material_type": "Notes",
                "file": (io.BytesIO(PDF_BYTES), "f.pdf", "application/pdf"),
            }, headers={"Accept": "application/json"})
            self.assertEqual(up.status_code, 502)
            self.assertEqual(self.db.storage_reservations.count_documents({"status": "reserved"}), 0)


if __name__ == "__main__":
    unittest.main()
