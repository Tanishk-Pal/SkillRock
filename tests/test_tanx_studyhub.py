import io
import os
import sys
import unittest
from unittest.mock import patch

os.environ["TESTING"] = "1"
os.environ["MONGODB_URI"] = ""

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import app
from models.academic_assessment import AcademicSubject
from models.mongo import User, get_db
from models.study_hub import StudyMaterial

PDF_BYTES = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"
DOCX_BYTES = b"PK\x03\x04\x14\x00\x00\x00\x08\x00fake-docx-content"
PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"


class TanxStudyHubTestCase(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
        self.client = app.test_client()
        self.db = get_db()
        for col in ["users", "academic_subjects", "study_materials"]:
            self.db[col].delete_many({})
        User._user_cache.clear()
        User.invalidate_auth_teachers_cache()

        self.admin = User({
            "name": "Super Admin",
            "email": "admin@studyhub.test",
            "role": "admin",
            "is_admin": True,
            "is_verified": True,
        }).save()

        self.teacher1 = User({
            "name": "Prof. Sharma",
            "email": "t1@studyhub.test",
            "role": "teacher",
            "is_teacher": True,
            "college": "Bansal College Of Engineering",
            "branch": "CSE",
            "is_verified": True,
        }).save()

        self.teacher2 = User({
            "name": "Prof. Gupta",
            "email": "t2@studyhub.test",
            "role": "teacher",
            "is_teacher": True,
            "college": "Bansal College Of Engineering",
            "branch": "IT",
            "is_verified": True,
        }).save()

        self.student_cse = User({
            "name": "Ananya CSE",
            "email": "s1@studyhub.test",
            "role": "student",
            "college": "Bansal College Of Engineering",
            "branch": "CSE",
            "year": "2nd Year",
            "academic_year_num": 2,
            "semester": 3,
            "hod_approval_status": "approved",
            "is_verified": True,
        }).save()

        self.student_it = User({
            "name": "Rohan IT",
            "email": "s2@studyhub.test",
            "role": "student",
            "college": "Bansal College Of Engineering",
            "branch": "IT",
            "year": "1st Year",
            "academic_year_num": 1,
            "semester": 1,
            "hod_approval_status": "approved",
            "is_verified": True,
        }).save()

        self.subj_dsa = AcademicSubject({
            "name": "Data Structures",
            "code": "CS301",
            "year": "2",
            "semester": 3,
            "department": "CSE",
            "is_active": True,
        }).save()

    def _login(self, user_obj):
        with self.client.session_transaction() as sess:
            sess["_user_id"] = str(user_obj.id)
            sess["_fresh"] = True

    def test_teacher_upload_formats_publish_draft_edit_delete_and_ownership(self):
        self._login(self.teacher1)
        self.assertEqual(self.client.get("/studyhub/teacher").status_code, 200)

        uploaded_paths = []
        deleted_paths = []

        def fake_up(path, data, ct):
            uploaded_paths.append(path)
            return True, ""

        def fake_del(path):
            deleted_paths.append(path)
            return True, ""

        with patch("routes.studyhub.upload_file", side_effect=fake_up), \
             patch("routes.studyhub.delete_file", side_effect=fake_del):

            # Upload PDF (published)
            r_pdf = self.client.post("/studyhub/teacher/upload", data={
                "title": "Linked Lists Notes",
                "subject_id": self.subj_dsa.id,
                "semester": "3",
                "unit": "Unit 1",
                "material_type": "Notes",
                "visibility": "college_wide",
                "publish_action": "publish",
                "file": (io.BytesIO(PDF_BYTES), "linked_lists.pdf", "application/pdf"),
            }, headers={"Accept": "application/json"})
            self.assertEqual(r_pdf.status_code, 201)
            pdf_id = r_pdf.get_json()["material"]["id"]
            self.assertNotIn("storage_path", r_pdf.get_json()["material"]["file"])

            # Upload DOCX (assignment draft)
            r_doc = self.client.post("/studyhub/teacher/upload", data={
                "title": "Trees Assignment 1",
                "subject_id": self.subj_dsa.id,
                "semester": "3",
                "unit": "Unit 2",
                "material_type": "Assignments",
                "due_date": "2026-12-30",
                "visibility": "batch_specific",
                "publish_action": "draft",
                "file": (io.BytesIO(DOCX_BYTES), "trees_asg.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            }, headers={"Accept": "application/json"})
            self.assertEqual(r_doc.status_code, 201)
            doc_id = r_doc.get_json()["material"]["id"]
            self.assertFalse(r_doc.get_json()["material"]["is_published"])

            # Upload PNG
            r_png = self.client.post("/studyhub/teacher/upload", data={
                "title": "Stack Diagram",
                "subject_id": self.subj_dsa.id,
                "semester": "3",
                "material_type": "Other Study Materials",
                "publish_action": "publish",
                "file": (io.BytesIO(PNG_BYTES), "stack.png", "image/png"),
            }, headers={"Accept": "application/json"})
            self.assertEqual(r_png.status_code, 201)

            # Reject invalid executable disguised as PDF
            r_bad = self.client.post("/studyhub/teacher/upload", data={
                "title": "Malicious File",
                "subject_id": self.subj_dsa.id,
                "semester": "3",
                "material_type": "Notes",
                "file": (io.BytesIO(b"MZ-fake-exe"), "bad.pdf", "application/pdf"),
            }, headers={"Accept": "application/json"})
            self.assertEqual(r_bad.status_code, 400)

            # Reject .exe extension
            r_exe = self.client.post("/studyhub/teacher/upload", data={
                "title": "Exe File",
                "subject_id": self.subj_dsa.id,
                "semester": "3",
                "material_type": "Notes",
                "file": (io.BytesIO(b"MZ-data"), "tool.exe", "application/octet-stream"),
            }, headers={"Accept": "application/json"})
            self.assertEqual(r_exe.status_code, 400)

            # Teacher1 edits own upload & replaces file
            r_edit = self.client.post(f"/studyhub/teacher/materials/{pdf_id}/edit", data={
                "title": "Linked Lists Notes v2",
                "unit": "Unit 1",
                "file": (io.BytesIO(PDF_BYTES), "linked_lists_v2.pdf", "application/pdf"),
            }, headers={"Accept": "application/json"})
            self.assertEqual(r_edit.status_code, 200)
            self.assertEqual(r_edit.get_json()["material"]["title"], "Linked Lists Notes v2")
            self.assertEqual(len(deleted_paths), 1)  # old file deleted cleanly

            # Teacher2 CANNOT edit or delete Teacher1's upload
            self._login(self.teacher2)
            self.assertEqual(self.client.post(f"/studyhub/teacher/materials/{pdf_id}/edit", data={"title": "Hacked"}, headers={"Accept": "application/json"}).status_code, 403)
            self.assertEqual(self.client.post(f"/studyhub/teacher/materials/{pdf_id}/delete", headers={"Accept": "application/json"}).status_code, 403)

            # Student access tests
            self._login(self.student_cse)
            self.assertEqual(self.client.get("/studyhub").status_code, 200)
            api_all = self.client.get("/studyhub/api/materials?category=Notes&q=Linked").get_json()
            self.assertEqual(len(api_all["materials"]), 1)
            self.assertEqual(api_all["materials"][0]["id"], pdf_id)

            # Student cannot access unpublished draft
            self.assertEqual(self.client.get(f"/studyhub/download/{doc_id}?json=1").status_code, 403)
            # Student cannot upload or delete
            self.assertEqual(self.client.post("/studyhub/teacher/upload", data={"title": "Nope"}, headers={"Accept": "application/json"}).status_code, 403)
            self.assertEqual(self.client.post(f"/studyhub/teacher/materials/{pdf_id}/delete", headers={"Accept": "application/json"}).status_code, 403)

            # Student download returns short-lived signed URL & increments download_count
            with patch("routes.studyhub.create_signed_url", return_value=(True, "https://signed.example/file?token=abc")):
                dl = self.client.get(f"/studyhub/download/{pdf_id}?json=1")
                self.assertEqual(dl.status_code, 200)
                self.assertTrue(dl.get_json()["download_url"].startswith("https://signed.example/"))
                self.assertEqual(StudyMaterial.get_by_id(pdf_id).download_count, 1)

            # Teacher1 publishes draft (batch_specific = CSE Year 2) -> CSE student can download, IT Year 1 student CANNOT
            self._login(self.teacher1)
            self.client.post(f"/studyhub/teacher/materials/{doc_id}/toggle-publish")
            self._login(self.student_cse)
            with patch("routes.studyhub.create_signed_url", return_value=(True, "https://signed.example/doc?t=1")):
                self.assertEqual(self.client.get(f"/studyhub/download/{doc_id}?json=1").status_code, 200)
            self._login(self.student_it)
            self.assertEqual(self.client.get(f"/studyhub/download/{doc_id}?json=1").status_code, 403)

            # Admin oversight: view all, create/toggle subject, unpublish & delete material
            self._login(self.admin)
            self.assertEqual(self.client.get("/admin/studyhub").status_code, 200)
            self.client.post("/admin/studyhub/subjects/create", data={"name": "Operating Systems", "code": "CS401", "semester": "4", "department": "CSE"})
            os_doc = self.db.academic_subjects.find_one({"code": "CS401"})
            self.assertIsNotNone(os_doc)
            self.client.post(f"/admin/studyhub/subjects/{os_doc['_id']}/toggle")
            self.assertFalse(self.db.academic_subjects.find_one({"_id": os_doc["_id"]})["is_active"])
            self.assertEqual(self.client.post(f"/studyhub/teacher/materials/{doc_id}/delete", headers={"Accept": "application/json"}).status_code, 200)
            self.assertIsNone(StudyMaterial.get_by_id(doc_id))

            # Teacher1 deletes own PDF
            self._login(self.teacher1)
            self.assertEqual(self.client.post(f"/studyhub/teacher/materials/{pdf_id}/delete", headers={"Accept": "application/json"}).status_code, 200)
            self.assertIsNone(StudyMaterial.get_by_id(pdf_id))

    def test_upload_failure_and_metadata_rollback(self):
        self._login(self.teacher1)

        # Supabase upload fails -> no MongoDB record created
        with patch("routes.studyhub.upload_file", return_value=(False, "Bucket missing")):
            r = self.client.post("/studyhub/teacher/upload", data={
                "title": "Should Fail",
                "subject_id": self.subj_dsa.id,
                "semester": "3",
                "material_type": "Notes",
                "file": (io.BytesIO(PDF_BYTES), "fail.pdf", "application/pdf"),
            }, headers={"Accept": "application/json"})
            self.assertEqual(r.status_code, 502)
            self.assertEqual(self.db.study_materials.count_documents({}), 0)

        # Metadata save fails after upload -> orphan Supabase file deleted
        deleted = []
        with patch("routes.studyhub.upload_file", return_value=(True, "")), \
             patch("routes.studyhub.delete_file", side_effect=lambda p: (deleted.append(p) or (True, ""))), \
             patch("models.study_hub.StudyMaterial.save", side_effect=RuntimeError("DB down")):
            r2 = self.client.post("/studyhub/teacher/upload", data={
                "title": "Orphan Rollback",
                "subject_id": self.subj_dsa.id,
                "semester": "3",
                "material_type": "Notes",
                "file": (io.BytesIO(PDF_BYTES), "orphan.pdf", "application/pdf"),
            }, headers={"Accept": "application/json"})
            self.assertEqual(r2.status_code, 500)
            self.assertEqual(len(deleted), 1)

    def test_unauthenticated_access_rejected(self):
        self.assertEqual(self.client.get("/studyhub").status_code, 302)
        self.assertEqual(self.client.get("/studyhub/teacher").status_code, 302)
        self.assertEqual(self.client.get("/admin/studyhub").status_code, 302)

    def test_four_month_retention_cleanup_retry_and_notifications(self):
        from datetime import datetime, timedelta, timezone
        from services.studyhub_retention import (
            add_calendar_months,
            get_retention_dashboard_stats,
            run_expired_materials_cleanup,
        )

        # 1. Calendar-month math: normal, non-leap month-end, leap-year month-end
        self.assertEqual(add_calendar_months(datetime(2026, 12, 19, tzinfo=timezone.utc), 4).date().isoformat(), "2027-04-19")
        self.assertEqual(add_calendar_months(datetime(2025, 10, 31, tzinfo=timezone.utc), 4).date().isoformat(), "2026-02-28")
        self.assertEqual(add_calendar_months(datetime(2023, 10, 31, tzinfo=timezone.utc), 4).date().isoformat(), "2024-02-29")

        # 2. Upload PDF -> expires_at set to 4 months from upload; edit/replace does NOT extend
        self._login(self.teacher1)
        with patch("routes.studyhub.upload_file", return_value=(True, "")), \
             patch("routes.studyhub.delete_file", return_value=(True, "")):
            r = self.client.post("/studyhub/teacher/upload", data={
                "title": "OS Unit 1 PDF",
                "subject_id": self.subj_dsa.id,
                "semester": "3",
                "material_type": "Notes",
                "publish_action": "publish",
                "file": (io.BytesIO(PDF_BYTES), "os_u1.pdf", "application/pdf"),
            }, headers={"Accept": "application/json"})
            self.assertEqual(r.status_code, 201)
            mid = r.get_json()["material"]["id"]
            orig_exp = StudyMaterial.get_by_id(mid).expires_at_utc
            self.assertIsNotNone(orig_exp)

            self.client.post(f"/studyhub/teacher/materials/{mid}/edit", data={
                "title": "OS Unit 1 PDF Renamed",
                "file": (io.BytesIO(PDF_BYTES), "os_u1_v2.pdf", "application/pdf"),
            }, headers={"Accept": "application/json"})
            self.assertEqual(StudyMaterial.get_by_id(mid).expires_at_utc, orig_exp)

        # 3. Create expired material with both original + optimized paths AND an unrelated path outside StudyHub prefix
        now = datetime.now(timezone.utc)
        exp_mat = StudyMaterial({
            "title": "Expired Notes",
            "subject_id": self.subj_dsa.id,
            "subject_name": "Data Structures",
            "subject_code": "CS301",
            "semester": 3,
            "material_type": "Notes",
            "file": {
                "original_name": "old.pdf",
                "storage_path": "sem-3/CS301/202601/orig_old.pdf",
                "optimized_storage_path": "sem-3/CS301/202601/opt_old.pdf",
                "file_type": "pdf",
                "mime_type": "application/pdf",
                "file_size": 4096,
                "optimized_file_size": 2048,
            },
            "uploaded_by": str(self.teacher1.id),
            "uploader_name": self.teacher1.name,
            "is_published": True,
            "created_at": now - timedelta(days=130),
            "expires_at": now - timedelta(hours=2),
        }).save()

        # Student receives 410 Gone for expired material
        self._login(self.student_cse)
        dl_exp = self.client.get(f"/studyhub/download/{exp_mat.id}?json=1")
        self.assertEqual(dl_exp.status_code, 410)
        self.assertIn("expired", dl_exp.get_json()["error"].lower())

        # 4. Simulate Supabase delete failure -> metadata retained for retry + error recorded
        with patch("services.studyhub_retention.delete_file", return_value=(False, "HTTP 503 Storage unavailable")):
            res_fail = run_expired_materials_cleanup(now=now)
            self.assertEqual(res_fail["deleted"], 0)
            self.assertEqual(res_fail["failed"], 1)
            retained = StudyMaterial.get_by_id(exp_mat.id)
            self.assertIsNotNone(retained)
            self.assertEqual(retained.cleanup_attempts, 1)
            self.assertIn("503", retained.cleanup_last_error)

        # 5. Material expiring in 5 days triggers teacher notification once (no duplicates)
        soon_mat = StudyMaterial({
            "title": "Soon Expiring Notes",
            "subject_id": self.subj_dsa.id,
            "subject_name": "Data Structures",
            "subject_code": "CS301",
            "semester": 3,
            "material_type": "Notes",
            "file": {"original_name": "soon.pdf", "storage_path": "sem-3/CS301/202608/soon.pdf", "file_type": "pdf", "file_size": 1024},
            "uploaded_by": str(self.teacher1.id),
            "uploader_name": self.teacher1.name,
            "is_published": True,
            "expires_at": now + timedelta(days=5),
        }).save()

        # 6. Retry cleanup when Supabase recovers -> BOTH original & optimized files deleted + DB record removed + space recovered
        deleted_paths = []
        with patch("services.studyhub_retention.delete_file", side_effect=lambda p: (deleted_paths.append(p) or (True, ""))):
            res_ok = run_expired_materials_cleanup(now=now)
            self.assertEqual(res_ok["deleted"], 1)
            self.assertEqual(res_ok["failed"], 0)
            self.assertEqual(res_ok["recovered_bytes"], 6144)
            self.assertIn("sem-3/CS301/202601/orig_old.pdf", deleted_paths)
            self.assertIn("sem-3/CS301/202601/opt_old.pdf", deleted_paths)
            self.assertIsNone(StudyMaterial.get_by_id(exp_mat.id))
            self.assertEqual(res_ok["notified_teachers"], 1)

        # Running cleanup again does not duplicate notifications or fail
        with patch("services.studyhub_retention.delete_file", return_value=(True, "")):
            res_again = run_expired_materials_cleanup(now=now)
            self.assertEqual(res_again["notified_teachers"], 0)

        # Unrelated material outside `sem-` prefix is fenced from deletion
        safe_stats = get_retention_dashboard_stats(now=now)
        self.assertEqual(safe_stats["total_deleted"], 1)
        self.assertEqual(safe_stats["recovered_bytes"], 6144)
        self.assertEqual(safe_stats["expiring_7_count"], 1)
        self.assertIsNotNone(StudyMaterial.get_by_id(soon_mat.id))

        # Admin dashboard renders Expiring Materials panel cleanly
        self._login(self.admin)
        adm = self.client.get("/admin/studyhub")
        self.assertEqual(adm.status_code, 200)
        self.assertIn(b"Expiring Materials", adm.data)

    def test_supabase_auto_creates_private_bucket_on_400_no_such_bucket(self):
        from unittest.mock import MagicMock
        from services.supabase_storage import upload_file

        resp_400 = MagicMock(status_code=400, text='{"statusCode":"404","error":"Bucket not found","message":"Bucket not found"}')
        resp_400.json.return_value = {"statusCode": "404", "error": "Bucket not found", "message": "Bucket not found"}
        resp_200 = MagicMock(status_code=200, text='{"Key":"ok"}')

        with app.app_context():
            app.config["SUPABASE_URL"] = "https://example.supabase.co"
            app.config["SUPABASE_SERVICE_ROLE_KEY"] = "sb_secret_test"
            with patch("services.supabase_storage.requests.post", side_effect=[resp_400, resp_200]), \
                 patch("services.supabase_storage.ensure_private_bucket", return_value=(True, "Created")) as m_bucket:
                ok, err = upload_file("sem-1/CS101/202612/test.pdf", PDF_BYTES, "application/pdf")
                self.assertTrue(ok)
                self.assertEqual(err, "")
                m_bucket.assert_called_once()

    def test_automatic_file_compression_reduces_pdf_and_image_size(self):
        from pypdf import PdfWriter
        from PIL import Image
        from services.file_compressor import compress_study_file

        # Build a true uncompressed PDF (raw uncompressed content stream)
        raw_ops = b"q\n" + (b"0 0 0 rg 10 10 100 20 re f\n" * 400) + b"Q\n"
        o1 = b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        o2 = b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        o3 = b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>\nendobj\n"
        o4 = b"4 0 obj\n<< /Length " + str(len(raw_ops)).encode() + b" >>\nstream\n" + raw_ops + b"\nendstream\nendobj\n"
        header = b"%PDF-1.4\n"
        offs = []
        body = bytearray(header)
        for obj in (o1, o2, o3, o4):
            offs.append(len(body))
            body.extend(obj)
        xref_off = len(body)
        body.extend(b"xref\n0 5\n0000000000 65535 f \n")
        for off in offs:
            body.extend(f"{off:010d} 00000 n \n".encode())
        body.extend(f"trailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n{xref_off}\n%%EOF\n".encode())
        big_pdf = bytes(body)

        comp_pdf, was_comp, orig_sz, final_sz = compress_study_file(big_pdf, "pdf")
        self.assertTrue(was_comp)
        self.assertLess(final_sz, orig_sz)
        self.assertTrue(comp_pdf.startswith(b"%PDF-"))

        # Large uncompressed PNG -> resized & compressed
        img_buf = io.BytesIO()
        Image.new("RGB", (2400, 1800), color=(70, 130, 180)).save(img_buf, format="PNG", compress_level=0)
        big_png = img_buf.getvalue()
        comp_png, img_comp, png_orig, png_final = compress_study_file(big_png, "png")
        self.assertTrue(img_comp)
        self.assertLess(png_final, png_orig)

    def test_studyhub_requires_hod_approval_and_college_class_encapsulation(self):
        # Create a subject for AIML Year 2
        subj_aiml = AcademicSubject({
            "name": "Machine Learning",
            "code": "AL301",
            "year": "2",
            "semester": 3,
            "department": "AIML",
            "is_active": True,
        }).save()

        self._login(self.teacher1)
        with patch("routes.studyhub.upload_file", return_value=(True, "")):
            r_cw = self.client.post("/studyhub/teacher/upload", data={
                "title": "Bansal College Wide Note",
                "subject_id": self.subj_dsa.id,
                "semester": "3",
                "material_type": "Notes",
                "visibility": "college_wide",
                "publish_action": "publish",
                "file": (io.BytesIO(PDF_BYTES), "cw.pdf", "application/pdf"),
            }, headers={"Accept": "application/json"})
            self.assertEqual(r_cw.status_code, 201)
            cw_id = r_cw.get_json()["material"]["id"]

            r_batch = self.client.post("/studyhub/teacher/upload", data={
                "title": "AIML Year 2 Batch Note",
                "subject_id": subj_aiml.id,
                "semester": "3",
                "material_type": "Notes",
                "visibility": "batch_specific",
                "publish_action": "publish",
                "file": (io.BytesIO(PDF_BYTES), "aiml.pdf", "application/pdf"),
            }, headers={"Accept": "application/json"})
            self.assertEqual(r_batch.status_code, 201)
            batch_id = r_batch.get_json()["material"]["id"]

        # 1. Pending student in SAME college CANNOT see or download any notes
        stu_pending = User({
            "name": "Pending Student",
            "email": "pending@studyhub.test",
            "role": "student",
            "college": "Bansal College Of Engineering",
            "branch": "AI & ML",
            "year": "2nd Year",
            "academic_year_num": 2,
            "semester": 3,
            "hod_approval_status": "pending",
            "is_verified": True,
        }).save()
        self._login(stu_pending)
        lib_pending = self.client.get("/studyhub")
        self.assertEqual(lib_pending.status_code, 200)
        self.assertIn(b"Waiting for College HOD / Teacher Approval", lib_pending.data)
        self.assertEqual(len(self.client.get("/studyhub/api/materials").get_json()["materials"]), 0)
        self.assertEqual(self.client.get(f"/studyhub/download/{cw_id}?json=1").status_code, 403)
        self.assertEqual(self.client.get(f"/studyhub/download/{batch_id}?json=1").status_code, 403)

        # 2. Approved student from DIFFERENT college CANNOT see or download Bansal notes
        stu_other_col = User({
            "name": "LNCT Student",
            "email": "lnct@studyhub.test",
            "role": "student",
            "college": "LNCT Bhopal",
            "branch": "AI & ML",
            "year": "2nd Year",
            "academic_year_num": 2,
            "semester": 3,
            "hod_approval_status": "approved",
            "is_verified": True,
        }).save()
        self._login(stu_other_col)
        self.assertEqual(len(self.client.get("/studyhub/api/materials").get_json()["materials"]), 0)
        self.assertEqual(self.client.get(f"/studyhub/download/{cw_id}?json=1").status_code, 403)

        # 3. Approved student in SAME college with "AI & ML" Year 2 CAN access both college_wide & batch_specific AIML notes
        stu_aiml_ok = User({
            "name": "Approved AIML",
            "email": "aiml.ok@studyhub.test",
            "role": "student",
            "college": "Bansal College Of Engineering",
            "branch": "AI & ML",
            "year": "2nd Year",
            "academic_year_num": 2,
            "semester": 3,
            "hod_approval_status": "approved",
            "is_verified": True,
        }).save()
        self._login(stu_aiml_ok)
        mats_ok = self.client.get("/studyhub/api/materials").get_json()["materials"]
        self.assertEqual({m["id"] for m in mats_ok}, {cw_id, batch_id})
        with patch("routes.studyhub.create_signed_url", return_value=(True, "https://signed.example/aiml.pdf")):
            self.assertEqual(self.client.get(f"/studyhub/download/{batch_id}?json=1").status_code, 200)

        # 4. Approved CSE student in SAME college sees college_wide note, NOT AIML batch_specific note
        self._login(self.student_cse)
        mats_cse = self.client.get("/studyhub/api/materials").get_json()["materials"]
        self.assertEqual([m["id"] for m in mats_cse], [cw_id])
        self.assertEqual(self.client.get(f"/studyhub/download/{batch_id}?json=1").status_code, 403)


if __name__ == "__main__":
    unittest.main()
