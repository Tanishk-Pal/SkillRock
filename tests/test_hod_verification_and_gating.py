import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

os.environ["TESTING"] = "1"
os.environ["MONGODB_URI"] = ""

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import app
from models.mongo import get_db, User
from models.academic_assessment import AcademicSubject, CollegeAssessment


class HodVerificationAndGatingTestCase(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
        self.client = app.test_client()
        self.db = get_db()
        for col in ["users", "academic_subjects", "college_assessments", "college_assessment_attempts"]:
            self.db[col].delete_many({})

        self.admin = User({
            "name": "Super Admin",
            "email": "admin@skillrock.test",
            "role": "admin",
            "is_admin": True,
            "is_verified": True,
        }).save()

        self.hod_candidate = User({
            "name": "Dr. Verma",
            "email": "hod@skillrock.test",
            "role": "student",
            "is_verified": True,
        })
        self.hod_candidate.set_password("HodPass123!")
        self.hod_candidate.save()

        self.student = User({
            "name": "Rohan Kumar",
            "email": "rohan@skillrock.test",
            "role": "student",
            "is_verified": True,
        })
        self.student.set_password("StuPass123!")
        self.student.save()

        self.subj1 = AcademicSubject({
            "name": "C Programming",
            "code": "CS101",
            "department": "CSE",
            "year": 1,
            "semester": 1,
        }).save()

        self.subj2 = AcademicSubject({
            "name": "Data Structures",
            "code": "CS301",
            "department": "CSE",
            "year": 2,
            "semester": 3,
        }).save()

        now = datetime.now(timezone.utc)
        self.test_yr1 = CollegeAssessment({
            "title": "1st Year C Unit Test",
            "slug": "yr1-c-unit-test",
            "subject_id": str(self.subj1.id),
            "subject_name": self.subj1.name,
            "subject_code": self.subj1.code,
            "academic_year": "1",
            "semester": 1,
            "department": "CSE",
            "teacher_id": str(self.admin.id),
            "teacher_name": "Prof",
            "duration_minutes": 30,
            "total_marks": 10.0,
            "passing_marks": 4.0,
            "start_datetime": now - timedelta(minutes=10),
            "end_datetime": now + timedelta(hours=2),
            "questions_data": [{"id": "q_1", "question_type": "mcq", "question_text": "Size of char?", "marks": 1.0, "options": [{"id": "opt_1", "text": "1 byte"}, {"id": "opt_2", "text": "4 bytes"}], "correct_answers": ["opt_1"]}],
            "status": CollegeAssessment.STATUS_PUBLISHED,
        }).save()

        self.test_yr2 = CollegeAssessment({
            "title": "2nd Year DSA Unit Test",
            "slug": "yr2-dsa-unit-test",
            "subject_id": str(self.subj2.id),
            "subject_name": self.subj2.name,
            "subject_code": self.subj2.code,
            "academic_year": "2",
            "semester": 3,
            "department": "CSE",
            "teacher_id": str(self.admin.id),
            "teacher_name": "Prof",
            "duration_minutes": 30,
            "total_marks": 10.0,
            "passing_marks": 4.0,
            "start_datetime": now - timedelta(minutes=10),
            "end_datetime": now + timedelta(hours=2),
            "questions_data": [{"id": "q_1", "question_type": "mcq", "question_text": "FIFO structure?", "marks": 1.0, "options": [{"id": "opt_1", "text": "Queue"}, {"id": "opt_2", "text": "Stack"}], "correct_answers": ["opt_1"]}],
            "status": CollegeAssessment.STATUS_PUBLISHED,
        }).save()

    def _login_session(self, user_obj):
        with self.client.session_transaction() as sess:
            sess["_user_id"] = str(user_obj.id)
            sess["_fresh"] = True

    def test_end_to_end_hod_post_student_onboarding_and_year_gating(self):
        # 1. Admin appoints Dr. Verma as HOD for Bansal College Of Engineering + CSE
        self._login_session(self.admin)
        resp = self.client.post("/admin/teachers/assign", data={
            "email": "hod@skillrock.test",
            "post_role": "hod",
            "hod_college": "Bansal College Of Engineering",
            "hod_department": "CSE",
            "teacher_title": "HOD CSE",
        }, follow_redirects=False)
        self.assertIn(resp.status_code, (302, 200))
        hod_refreshed = User.get_by_id(self.hod_candidate.id)
        self.assertTrue(hod_refreshed.is_hod)
        self.assertEqual(hod_refreshed.hod_department, "CSE")
        self.assertEqual(hod_refreshed.hod_college, "Bansal College Of Engineering")

        # Legacy pre-authorized HOD invitation (like skillrockk@gmail.com with title="HOD") auto-promotes on lookup
        self.db.authorized_teachers.insert_one({
            "email": "legacy_hod@skillrock.test",
            "title": "HOD",
            "specialization": "General Faculty",
        })
        leg = User({"name": "SkillRock HOD", "email": "legacy_hod@skillrock.test", "role": "student"}).save()
        leg_loaded = User.get_by_id(leg.id)
        self.assertTrue(leg_loaded.is_hod)
        self.assertTrue(leg_loaded.is_teacher)

        # 2. Student logs in via /login -> redirected to /profile/academic-setup
        self.client.get("/logout")
        login_resp = self.client.post("/login", data={
            "email": "rohan@skillrock.test",
            "password": "StuPass123!",
        }, follow_redirects=False)
        self.assertEqual(login_resp.status_code, 302)
        self.assertIn("/profile/academic-setup", login_resp.location)

        # 3. Student submits Name, College, 1st Year, Sem 1, CSE (NO manual HOD selection!) -> auto-routed to Dr. Verma
        setup_resp = self.client.post("/profile/academic-setup", data={
            "name": "Rohan Kumar",
            "college": "Bansal College Of Engineering",
            "year": "1st Year",
            "semester": "1",
            "branch": "CSE",
        }, follow_redirects=False)
        self.assertEqual(setup_resp.status_code, 302)

        stu_pending = User.get_by_id(self.student.id)
        self.assertEqual(stu_pending.hod_approval_status, "pending")
        self.assertEqual(stu_pending.college, "Bansal College Of Engineering")
        self.assertEqual(stu_pending.assigned_hod_id, str(hod_refreshed.id))
        self.assertEqual(stu_pending.academic_year_num, 1)
        self.assertEqual(stu_pending.semester, 1)
        self.assertEqual(stu_pending.branch, "CSE")

        # 4. While pending: /test-series hides teacher tests & /teacher/exam/<slug> blocks
        ts_pending = self.client.get("/test-series")
        self.assertEqual(ts_pending.status_code, 200)
        self.assertIn(b"Pending HOD Approval", ts_pending.data)
        self.assertNotIn(b"1st Year C Unit Test", ts_pending.data)

        exam_blocked = self.client.get(f"/teacher/exam/{self.test_yr1.slug}", follow_redirects=False)
        self.assertEqual(exam_blocked.status_code, 302)

        # Regular SkillRock courses remain accessible
        courses_resp = self.client.get("/learning/courses")
        self.assertEqual(courses_resp.status_code, 200)

        # 5. HOD opens Teacher Workspace Approvals tab, exports Excel sheet, & Rejects first
        self._login_session(hod_refreshed)
        dash_resp = self.client.get("/teacher/assessments?tab=approvals")
        self.assertEqual(dash_resp.status_code, 200)
        self.assertIn(b"Rohan Kumar", dash_resp.data)
        self.assertIn(b"Bansal College Of Engineering", dash_resp.data)

        xlsx_resp = self.client.get("/teacher/hod/students/export")
        self.assertEqual(xlsx_resp.status_code, 200)
        self.assertIn("spreadsheetml", xlsx_resp.content_type)
        import io as _io, openpyxl as _ox
        wb = _ox.load_workbook(_io.BytesIO(xlsx_resp.data))
        rows = list(wb.active.iter_rows(values_only=True))
        self.assertTrue(any(r[0] == "Rohan Kumar" and r[2] == "Bansal College Of Engineering" for r in rows))

        rej_resp = self.client.post(f"/teacher/hod/students/{self.student.id}/decision", data={
            "decision": "reject",
            "reason": "Wrong section",
        })
        self.assertEqual(rej_resp.status_code, 302)

        # Rejected student still cannot view teacher tests
        self._login_session(User.get_by_id(self.student.id))
        ts_rej = self.client.get("/test-series")
        self.assertIn(b"Verification Declined by HOD", ts_rej.data)
        self.assertNotIn(b"1st Year C Unit Test", ts_rej.data)

        # 6. HOD Accepts student
        self._login_session(hod_refreshed)
        acc_resp = self.client.post(f"/teacher/hod/students/{self.student.id}/decision", data={
            "decision": "approve",
        })
        self.assertEqual(acc_resp.status_code, 302)

        # 7. Approved 1st Year Sem 1 CSE student sees 1st Year test, NOT 2nd Year test, and is blocked from 2nd Year exam URL
        self._login_session(User.get_by_id(self.student.id))
        ts_ok = self.client.get("/test-series")
        self.assertEqual(ts_ok.status_code, 200)
        self.assertIn(b"1st Year C Unit Test", ts_ok.data)
        self.assertNotIn(b"2nd Year DSA Unit Test", ts_ok.data)

        yr1_allowed = self.client.get(f"/teacher/exam/{self.test_yr1.slug}")
        self.assertEqual(yr1_allowed.status_code, 200)

        yr2_blocked = self.client.get(f"/teacher/exam/{self.test_yr2.slug}", follow_redirects=False)
        self.assertEqual(yr2_blocked.status_code, 302)


if __name__ == "__main__":
    unittest.main()
