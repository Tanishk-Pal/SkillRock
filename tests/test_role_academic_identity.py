import os
import sys
import unittest

os.environ["TESTING"] = "1"
os.environ["MONGODB_URI"] = ""

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import app
from models.mongo import User, get_db


class RoleAcademicIdentityTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False

    def setUp(self):
        self.client = app.test_client()
        self.db = get_db()
        User._user_cache.clear()
        User.invalidate_auth_teachers_cache()
        for col in ["users", "authorized_teachers", "notifications", "connections", "swap_requests", "sessions"]:
            self.db[col].delete_many({})

        self.admin = User({
            "name": "Super Admin",
            "email": "admin@identity.test",
            "role": "admin",
            "is_admin": True,
            "is_teacher": True,
            "is_verified": True,
        }).save()

        self.director = User({
            "name": "Dr. Director",
            "email": "director@identity.test",
            "role": "director",
            "is_director": True,
            "is_teacher": True,
            "director_approval_status": "approved",
            "director_college": "Bansal College Of Engineering",
            "college": "Bansal College Of Engineering",
            "hod_college": "Bansal College Of Engineering",
            "is_verified": True,
        }).save()

        self.hod = User({
            "name": "Prof. HOD",
            "email": "hod@identity.test",
            "role": "hod",
            "is_hod": True,
            "is_teacher": True,
            "college": "Bansal College Of Engineering",
            "hod_college": "Bansal College Of Engineering",
            "hod_department": "CSE",
            "branch": "CSE",
            "assigned_year": "all",
            "is_verified": True,
        }).save()

        # Legacy student account (no new nested subdocs yet)
        self.legacy_student = User({
            "name": "Legacy Student",
            "email": "legacy@identity.test",
            "role": "student",
            "college": "Bansal College Of Engineering",
            "branch": "CSE",
            "year": "1st Year",
            "semester": 1,
            "hod_approval_status": "approved",
            "assigned_hod_name": "Prof. HOD",
            "is_verified": True,
        }).save()

    def _login(self, user):
        User._user_cache.pop(str(user.id), None)
        with self.client.session_transaction() as sess:
            sess["_user_id"] = str(user.id)
            sess["_fresh"] = True

    def test_01_legacy_user_backward_compatibility_and_profile_render(self):
        self._login(self.legacy_student)
        r = self.client.get("/profile")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Student", r.data)
        self.assertIn(b"Verified", r.data)
        self.assertIn(b"Bansal College Of Engineering", r.data)

    def test_02_student_profile_edit_and_year_promotion_resets_verification(self):
        self._login(self.legacy_student)
        r = self.client.post("/profile/edit", data={
            "designation": "student",
            "name": "Legacy Student Updated",
            "college": "Bansal College Of Engineering",
            "academic_session": "2026-27",
            "degree": "B.Tech",
            "branch": "CSE",
            "year": "2nd Year",
            "semester": "4",
            "admission_year": "2025",
            "graduation_year": "2029",
            "bio": "Studying systems and algorithms.",
        }, follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"B.Tech", r.data)
        self.assertIn(b"2nd Year", r.data)
        self.assertIn(b"Pending Verification", r.data)

        refreshed = User.get_by_id(self.legacy_student.id)
        self.assertEqual(refreshed.hod_approval_status, "pending")
        self.assertEqual(refreshed.student_profile.get("degree"), "B.Tech")
        self.assertEqual(refreshed.student_profile.get("graduation_year"), 2029)
        self.assertEqual(refreshed.effective_designation, "student")

    def test_03_privilege_escalation_blocked_and_admin_rejected(self):
        unverified = User({
            "name": "Regular User",
            "email": "regular@identity.test",
            "role": "student",
            "college": "Bansal College Of Engineering",
            "is_verified": True,
        }).save()
        self._login(unverified)

        # Cannot self-assign admin
        r_adm = self.client.post("/profile/edit", data={
            "designation": "admin",
            "name": "Regular User",
            "college": "Bansal College Of Engineering",
        })
        self.assertEqual(r_adm.status_code, 403)

        # Requesting HOD cannot grant is_hod immediately
        r_hod = self.client.post("/profile/edit", data={
            "designation": "hod",
            "name": "Regular User",
            "college": "Bansal College Of Engineering",
            "hod_department": "CSE",
            "official_designation_hod": "Head of Department",
            "hod_subjects_taught": "Compiler Design, OS",
            "hod_teaching_years": ["2", "3"],
        }, follow_redirects=True)
        self.assertEqual(r_hod.status_code, 200)
        u = User.get_by_id(unverified.id)
        self.assertFalse(u.is_hod)
        self.assertFalse(u.is_teacher)
        self.assertEqual(u.effective_designation, "student")
        self.assertEqual(u.requested_designation, "hod")
        self.assertEqual(u.pending_request_status, "pending")
        self.assertNotIn(b"badge-check", r_hod.data)

    def test_04_teacher_request_and_hod_verification_and_profile_view(self):
        applicant = User({
            "name": "Prof. Ankit",
            "email": "ankit@identity.test",
            "role": "student",
            "college": "Bansal College Of Engineering",
            "is_verified": True,
        }).save()
        self._login(applicant)
        r = self.client.post("/profile/edit", data={
            "designation": "teacher",
            "name": "Prof. Ankit",
            "college": "Bansal College Of Engineering",
            "academic_session": "2026-27",
            "teacher_department": "CSE",
            "faculty_position": "Assistant Professor",
            "subjects_taught": "Python, DSA, DBMS",
            "teaching_years": ["1", "2", "3"],
            "teaching_semesters": "1, 3, 5",
        }, follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        u = User.get_by_id(applicant.id)
        self.assertFalse(u.is_teacher)
        self.assertEqual(u.requested_designation, "teacher")

        # HOD approves Teacher
        self._login(self.hod)
        r_app = self.client.post(f"/teacher/hod/teacher-decision/{applicant.id}", data={"decision": "approve"}, follow_redirects=False)
        self.assertIn(r_app.status_code, (200, 302))

        self._login(User.get_by_id(applicant.id))
        r_prof = self.client.get("/profile")
        self.assertEqual(r_prof.status_code, 200)
        self.assertIn(b"Teacher / Faculty", r_prof.data)
        self.assertIn(b"Verified", r_prof.data)
        self.assertIn(b"Python", r_prof.data)
        self.assertIn(b"DSA", r_prof.data)

        # Changing college revokes verified teacher role until re-approved
        r_chg = self.client.post("/profile/edit", data={
            "designation": "teacher",
            "name": "Prof. Ankit",
            "college": "LNCT (Lakshmi Narain College of Technology)",
            "academic_session": "2026-27",
            "teacher_department": "CSE",
            "faculty_position": "Assistant Professor",
            "subjects_taught": "Python, DSA",
            "teaching_years": ["1", "2"],
        }, follow_redirects=True)
        self.assertEqual(r_chg.status_code, 200)
        u_after = User.get_by_id(applicant.id)
        self.assertFalse(u_after.is_teacher)
        self.assertEqual(u_after.requested_designation, "teacher")
        self.assertEqual(u_after.pending_request_status, "pending")

    def test_05_director_approves_hod_and_admin_approves_principal(self):
        # Principal applicant submits leadership profile
        prin = User({
            "name": "Dr. Principal",
            "email": "principal@identity.test",
            "role": "student",
            "college": "Bansal College Of Engineering",
            "is_verified": True,
        }).save()
        self._login(prin)
        r_sub = self.client.post("/profile/edit", data={
            "designation": "principal",
            "name": "Dr. Principal",
            "college": "Bansal College Of Engineering",
            "academic_session": "2026-27",
            "official_designation_leadership": "Principal",
            "responsibilities": "Academic leadership and institutional governance.",
        }, follow_redirects=True)
        self.assertEqual(r_sub.status_code, 200)
        self.assertFalse(User.get_by_id(prin.id).is_director)

        # Admin approves Principal
        self._login(self.admin)
        r_dec = self.client.post(f"/admin/directors/{prin.id}/decision", data={"decision": "approve"}, follow_redirects=False)
        self.assertIn(r_dec.status_code, (200, 302))

        prin_ok = User.get_by_id(prin.id)
        self.assertTrue(prin_ok.is_principal)
        self.assertTrue(prin_ok.is_director)
        self.assertEqual(prin_ok.effective_designation, "principal")
        self.assertEqual(prin_ok.effective_verification_status, "verified")

        self._login(prin_ok)
        r_p = self.client.get("/profile")
        self.assertEqual(r_p.status_code, 200)
        self.assertIn(b"Principal", r_p.data)
        self.assertIn(b"Verified", r_p.data)

    def test_06_core_modules_still_render(self):
        self._login(self.legacy_student)
        for path in ["/discover", "/learning/courses", "/learning/my-learning", "/test-series", "/connections", "/profile/edit"]:
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200, f"Route {path} failed with {resp.status_code}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
