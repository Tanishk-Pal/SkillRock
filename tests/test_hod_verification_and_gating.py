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
        for col in ["users", "authorized_teachers", "academic_subjects", "college_assessments", "college_assessment_attempts"]:
            self.db[col].delete_many({})
        User._user_cache.clear()
        User.invalidate_auth_teachers_cache()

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
        User.invalidate_auth_teachers_cache()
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

    def test_unverified_student_never_sees_tests_and_cheating_blocks_reattempt(self):
        # 1. Unverified student (even with NO HODs in DB) must NOT see any teacher tests on /test-series
        self.db.users.delete_many({"$or": [{"role": "hod"}, {"is_hod": True}]})
        self._login_session(self.student)
        ts_unverified = self.client.get("/test-series")
        self.assertEqual(ts_unverified.status_code, 200)
        self.assertNotIn(b"1st Year C Unit Test", ts_unverified.data)
        self.assertNotIn(b"2nd Year DSA Unit Test", ts_unverified.data)

        # 2. Approve student for Bansal College Of Engineering, Year 1, Sem 1, CSE
        stu = User.get_by_id(self.student.id)
        stu.college = "Bansal College Of Engineering"
        stu.year = "1st Year"
        stu.semester = 1
        stu.branch = "CSE"
        stu.hod_approval_status = "approved"
        stu.save()

        # Enable 2 attempts on test_yr1 so we prove cheating blocks re-attempt EVEN when max_attempts=2
        self.test_yr1.max_attempts = 2
        self.test_yr1.college = "Bansal College Of Engineering"
        self.test_yr1.save()

        # Student starts attempt and crosses 3 integrity warnings (warning_count = 4 > 3)
        self._login_session(stu)
        start_resp = self.client.post(f"/teacher/exam/{self.test_yr1.slug}", data={
            "student_name": "Rohan Kumar",
            "enrollment_no": "EN001",
            "student_email": "rohan@skillrock.test",
        })
        self.assertEqual(start_resp.status_code, 200)

        from models.academic_assessment import CollegeAssessmentAttempt
        att = CollegeAssessmentAttempt.get_active_attempt(str(stu.id), str(self.test_yr1.id))
        self.assertIsNotNone(att)
        for ev_type in ("tab_switch", "window_blur", "fullscreen_exit", "copy_attempt"):
            # Bypass 4s anti-cheat debounce in test without sleeping
            cur_att = CollegeAssessmentAttempt.get_by_id(att.id)
            if cur_att.integrity_events:
                cur_att.integrity_events[-1]["timestamp"] = (datetime.now(timezone.utc) - timedelta(seconds=10)).isoformat()
                cur_att.save()
            ev_resp = self.client.post(f"/teacher/exam/{att.id}/integrity-event", json={
                "event_type": ev_type,
                "details": f"Cheating event: {ev_type}",
            })
            self.assertEqual(ev_resp.status_code, 200)
        att = CollegeAssessmentAttempt.get_by_id(att.id)
        self.assertEqual(att.score, 0.0)
        self.assertEqual(att.status, CollegeAssessmentAttempt.STATUS_CANCELLED)

        # Re-attempt must be blocked on /teacher/exam/<slug> and marked Blocked on /test-series
        retry_resp = self.client.get(f"/teacher/exam/{self.test_yr1.slug}", follow_redirects=False)
        self.assertEqual(retry_resp.status_code, 302)
        ts_after = self.client.get("/test-series")
        self.assertIn(b"Blocked (Cheated", ts_after.data)

        # Teacher CSV export & HOD Excel export must both record the cheating + 0 marks
        self._login_session(self.admin)
        csv_resp = self.client.get(f"/teacher/assessments/{self.test_yr1.id}/export-csv")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn(b"CHEATED (BLOCKED)", csv_resp.data)
        self.assertIn(b"0.0", csv_resp.data)

        hod_xlsx = self.client.get("/teacher/hod/students/export")
        self.assertEqual(hod_xlsx.status_code, 200)
        import io as _io, openpyxl as _ox
        wb = _ox.load_workbook(_io.BytesIO(hod_xlsx.data))
        rows = list(wb.active.iter_rows(values_only=True))
        self.assertTrue(any("Cheated in '1st Year C Unit Test' (Marks: 0)" in str(cell) for r in rows for cell in r))

    def test_cse_alias_visibility_and_google_suite_questions_load(self):
        # 1. Approved 1st Year Sem 1 CSE student must see assessment with department="Computer Science & Engineering"
        now = datetime.now(timezone.utc)
        cse_full_test = CollegeAssessment({
            "title": "CSE Full Name Dept Test",
            "slug": "cse-full-dept-test",
            "subject_id": str(self.subj1.id),
            "subject_name": "Basic Electrical & Electronics",
            "subject_code": "EE101",
            "academic_year": "1",
            "semester": 1,
            "department": "Computer Science & Engineering",
            "teacher_id": str(self.admin.id),
            "teacher_name": "Prof",
            "duration_minutes": 30,
            "total_marks": 10.0,
            "passing_marks": 4.0,
            "start_datetime": now - timedelta(minutes=10),
            "end_datetime": now + timedelta(hours=2),
            "questions_data": [{"id": "q_1", "question_type": "mcq", "question_text": "Ohm law?", "marks": 1.0, "options": [{"id": "opt_1", "text": "V=IR"}, {"id": "opt_2", "text": "P=VI"}], "correct_answers": ["opt_1"]}],
            "status": CollegeAssessment.STATUS_PUBLISHED,
        }).save()

        stu = User.get_by_id(self.student.id)
        stu.college = "Bansal College Of Engineering"
        stu.year = "1st Year"
        stu.semester = 1
        stu.branch = "CSE"
        stu.hod_approval_status = "approved"
        stu.save()

        self._login_session(stu)
        ts_resp = self.client.get("/test-series")
        self.assertEqual(ts_resp.status_code, 200)
        self.assertIn(b"CSE Full Name Dept Test", ts_resp.data)

        # 2. Google/Amazon/TCS test suites must load > 0 questions (never Question 1 of 0)
        from models.default_test_series import ensure_company_test_suites
        from models.test_series import TestDefinition
        ensure_company_test_suites(self.db)
        g_r1 = TestDefinition.get_by_slug("google-round-1-gha-analytical")
        if not g_r1:
            g_tests = [t for t in TestDefinition.find_all({"is_published": True}) if "google" in t.slug.lower()]
            self.assertTrue(g_tests)
            g_r1 = g_tests[0]
        self.assertGreater(len(g_r1.questions), 0)

    def test_teacher_smart_on_off_toggle_starts_early_and_ends_anytime(self):
        now = datetime.now(timezone.utc)
        future_test = CollegeAssessment({
            "title": "Scheduled Future Unit Test",
            "slug": "future-unit-test",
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
            "start_datetime": now + timedelta(hours=3),
            "end_datetime": now + timedelta(hours=5),
            "questions_data": [{"id": "q_1", "question_type": "mcq", "question_text": "1+1?", "marks": 1.0, "options": [{"id": "opt_1", "text": "2"}, {"id": "opt_2", "text": "3"}], "correct_answers": ["opt_1"]}],
            "status": CollegeAssessment.STATUS_SCHEDULED,
        }).save()

        stu = User.get_by_id(self.student.id)
        stu.college = "Bansal College Of Engineering"
        stu.year = "1st Year"
        stu.semester = 1
        stu.branch = "CSE"
        stu.hod_approval_status = "approved"
        stu.save()

        # Initially Upcoming -> student cannot start
        self._login_session(stu)
        self.assertEqual(self.client.get(f"/teacher/exam/{future_test.slug}", follow_redirects=False).status_code, 302)

        # Teacher clicks ON -> immediately Live even though scheduled 3h in future
        self._login_session(self.admin)
        on_resp = self.client.post(f"/teacher/assessments/{future_test.id}/toggle-live", follow_redirects=False)
        self.assertEqual(on_resp.status_code, 302)
        self.assertEqual(CollegeAssessment.get_by_id(future_test.id).live_status, "Live")

        # Approved student can start right away
        self._login_session(stu)
        self.assertEqual(self.client.get(f"/teacher/exam/{future_test.slug}").status_code, 200)

        # Teacher clicks OFF -> immediately Closed and student is blocked
        self._login_session(self.admin)
        off_resp = self.client.post(f"/teacher/assessments/{future_test.id}/toggle-live", follow_redirects=False)
        self.assertEqual(off_resp.status_code, 302)
        self.assertEqual(CollegeAssessment.get_by_id(future_test.id).live_status, "Closed")

        self._login_session(stu)
        self.assertEqual(self.client.get(f"/teacher/exam/{future_test.slug}", follow_redirects=False).status_code, 302)

    def test_faculty_login_director_approval_and_branch_year_hod_appointment(self):
        # 1. Landing page exposes Teacher / HOD / Director Login button
        self.client.get("/logout")
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn(b"/faculty-login", home.data)

        # 2. Director signs up/in via /faculty-login -> redirected to /profile/faculty-setup?post=director
        fl_resp = self.client.post("/faculty-login", data={
            "post_choice": "director",
            "email": "director.lnct@college.edu",
            "password": "DirPass123!",
            "name": "Dr. Director LNCT",
        }, follow_redirects=False)
        self.assertEqual(fl_resp.status_code, 302)
        self.assertIn("/profile/faculty-setup", fl_resp.location)

        # 3. Director selects LNCT college -> status becomes pending
        fs_resp = self.client.post("/profile/faculty-setup", data={
            "post_choice": "director",
            "name": "Dr. Director LNCT",
            "college": "LNCT (Lakshmi Narain College of Technology)",
        }, follow_redirects=False)
        self.assertEqual(fs_resp.status_code, 302)

        dir_user = User.get_by_email("director.lnct@college.edu")
        self.assertEqual(dir_user.director_approval_status, "pending")
        self.assertEqual(dir_user.director_college, "LNCT (Lakshmi Narain College of Technology)")
        self.assertFalse(dir_user.is_director)

        # 4. Admin approves Director in /admin/directors/<id>/decision
        self._login_session(self.admin)
        adm_resp = self.client.post(f"/admin/directors/{dir_user.id}/decision", data={"decision": "approve"}, follow_redirects=False)
        self.assertEqual(adm_resp.status_code, 302)
        dir_approved = User.get_by_id(dir_user.id)
        self.assertTrue(dir_approved.is_director)
        self.assertEqual(dir_approved.director_approval_status, "approved")

        # 5. Approved Director opens Director Desk and appoints HOD for CSE Year 1
        self._login_session(dir_approved)
        desk = self.client.get("/teacher/assessments?tab=director_hods")
        self.assertEqual(desk.status_code, 200)
        self.assertIn(b"Director Desk", desk.data)

        app_resp = self.client.post("/teacher/director/appoint-hod", data={
            "email": "hod@skillrock.test",
            "hod_department": "CSE",
            "assigned_year": "1",
        }, follow_redirects=False)
        self.assertEqual(app_resp.status_code, 302)
        hod_user = User.get_by_email("hod@skillrock.test")
        self.assertTrue(hod_user.is_hod)
        self.assertEqual(hod_user.hod_department, "CSE")
        self.assertEqual(hod_user.hod_college, "LNCT (Lakshmi Narain College of Technology)")
        self.assertEqual(hod_user.effective_year_scope, "1")

        # 6. Registered HOD appears automatically on Director Desk for one-click approval (no email typing)
        self.client.get("/logout")
        self.client.post("/faculty-login", data={
            "post_choice": "hod",
            "email": "hod.it.yr2@college.edu",
            "password": "HodPass123!",
            "name": "Prof. IT HOD",
        }, follow_redirects=False)
        self.client.post("/profile/faculty-setup", data={
            "post_choice": "hod",
            "name": "Prof. IT HOD",
            "college": "LNCT (Lakshmi Narain College of Technology)",
            "branch": "IT",
            "assigned_year": "2",
        }, follow_redirects=False)

        pending_hod = User.get_by_email("hod.it.yr2@college.edu")
        self.assertEqual(pending_hod.faculty_request_status, "pending")
        self.assertFalse(pending_hod.is_hod)

        self._login_session(dir_approved)
        desk2 = self.client.get("/teacher/assessments?tab=director_hods")
        self.assertIn(b"hod.it.yr2@college.edu", desk2.data)
        self.assertIn(b"Approve HOD", desk2.data)

        dec_resp = self.client.post(f"/teacher/director/hod-decision/{pending_hod.id}", data={
            "decision": "approve",
            "hod_department": "IT",
            "assigned_year": "2",
        }, follow_redirects=False)
        self.assertEqual(dec_resp.status_code, 302)
        approved_hod2 = User.get_by_id(pending_hod.id)
        self.assertTrue(approved_hod2.is_hod)
        self.assertEqual(approved_hod2.hod_department, "IT")
        self.assertEqual(approved_hod2.effective_year_scope, "2")
        self.assertEqual(approved_hod2.faculty_request_status, "approved")

        # 7. Registered Teacher notifies matching HOD and appears on Faculty & Teachers (HOD) tab for one-click approval
        self.client.get("/logout")
        self.client.post("/faculty-login", data={
            "post_choice": "teacher",
            "email": "teacher.it.yr2@college.edu",
            "password": "TeachPass123!",
            "name": "Prof. IT Teacher",
        }, follow_redirects=False)
        self.client.post("/profile/faculty-setup", data={
            "post_choice": "teacher",
            "name": "Prof. IT Teacher",
            "college": "LNCT (Lakshmi Narain College of Technology)",
            "branch": "IT",
            "assigned_year": "2",
        }, follow_redirects=False)

        pending_teacher = User.get_by_email("teacher.it.yr2@college.edu")
        self.assertEqual(pending_teacher.faculty_request_status, "pending")
        self.assertFalse(pending_teacher.is_teacher)

        hod_notifs = list(self.db.notifications.find({"recipient_id": str(approved_hod2.id)}))
        self.assertTrue(any("/teacher/assessments?tab=teachers" in n.get("link", "") for n in hod_notifs))

        self._login_session(approved_hod2)
        t_tab = self.client.get("/teacher/assessments?tab=teachers")
        self.assertIn(b"teacher.it.yr2@college.edu", t_tab.data)
        self.assertIn(b"Approve Teacher", t_tab.data)

        t_dec = self.client.post(f"/teacher/hod/teacher-decision/{pending_teacher.id}", data={
            "decision": "approve",
        }, follow_redirects=False)
        self.assertEqual(t_dec.status_code, 302)
        approved_teacher = User.get_by_id(pending_teacher.id)
        self.assertTrue(approved_teacher.is_teacher)
        self.assertEqual(approved_teacher.role, "teacher")
        self.assertEqual(approved_teacher.effective_year_scope, "2")
        self.assertEqual(approved_teacher.faculty_request_status, "approved")

    def test_opencv_proctor_reference_35s_warning_and_auto_delete(self):
        import base64
        from unittest.mock import patch
        import cv2
        import numpy as np
        from services import proctor_cv
        from models.academic_assessment import CollegeAssessmentAttempt

        # Approve student & start test
        self.student.college = "Bansal College Of Engineering"
        self.student.branch = "CSE"
        self.student.year = "1st Year"
        self.student.semester = 1
        self.student.hod_approval_status = "approved"
        self.student.save()
        self._login_session(self.student)

        # Unmocked real OpenCV 4.x check: CascadeClassifier loads & rejects solid orange/blank shutter frame
        orange = np.full((180, 240, 3), (0, 140, 255), dtype=np.uint8)
        _, obuf = cv2.imencode(".jpg", orange)
        ob64 = "data:image/jpeg;base64," + base64.b64encode(obuf.tobytes()).decode("ascii")
        vres = self.client.post("/teacher/exam/validate-photo", json={"photo": ob64})
        self.assertEqual(vres.status_code, 200)
        self.assertFalse(vres.get_json()["ok"])
        self.assertIn("blank or covered", vres.get_json()["message"])

        # Create dummy JPEG frame with variance (not solid color)
        blank = np.zeros((180, 240, 3), dtype=np.uint8)
        cv2.rectangle(blank, (60, 30), (180, 150), (200, 200, 200), -1)
        _, buf = cv2.imencode(".jpg", blank)
        b64_img = "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")

        with patch("services.proctor_cv._detect_faces", return_value=[(60, 30, 120, 120)]):
            resp = self.client.post(f"/teacher/exam/{self.test_yr1.slug}", data={
                "student_name": self.student.name,
                "enrollment_no": "0101CS221099",
                "student_email": self.student.email,
                "semester": "1",
                "proctor_ref_photo": b64_img,
            }, follow_redirects=False)
            self.assertEqual(resp.status_code, 200)

        att_doc = self.db.college_assessment_attempts.find_one({"user_id": str(self.student.id), "assessment_id": str(self.test_yr1.id)})
        self.assertIsNotNone(att_doc)
        attempt = CollegeAssessmentAttempt(att_doc)
        self.assertTrue(proctor_cv.has_reference_photo(str(attempt.id)))

        # 2 faces appear at t=0 -> starts timer, no warning yet, camera_healthy=False
        with patch("services.proctor_cv._detect_faces", return_value=[(20, 20, 60, 60), (140, 20, 60, 60)]):
            r1 = self.client.post(f"/teacher/exam/{attempt.id}/proctor-frame", json={"frame": b64_img}).get_json()
            self.assertTrue(r1["anomaly"])
            self.assertFalse(r1["camera_healthy"])
            self.assertFalse(r1["warning_triggered"])

        # Simulate 7 seconds elapsed with 2+ faces -> 6s warning triggers
        self.db.college_assessment_attempts.update_one(
            {"_id": attempt._id},
            {"$set": {"proctor_anomaly_started_at": datetime.now(timezone.utc) - timedelta(seconds=7)}}
        )
        with patch("services.proctor_cv._detect_faces", return_value=[(20, 20, 60, 60), (140, 20, 60, 60)]):
            r2 = self.client.post(f"/teacher/exam/{attempt.id}/proctor-frame", json={"frame": b64_img}).get_json()
            self.assertTrue(r2["warning_triggered"])
            self.assertEqual(r2["warning_count"], 1)

        # Camera turned off for 7 seconds (past 4s integrity cooldown) -> triggers 2nd warning
        r_off1 = self.client.post(f"/teacher/exam/{attempt.id}/proctor-frame", json={"camera_off": True}).get_json()
        self.assertTrue(r_off1["camera_off"])
        self.assertFalse(r_off1["camera_healthy"])
        att_cur = self.db.college_assessment_attempts.find_one({"_id": attempt._id})
        ev_list = att_cur.get("integrity_events", [])
        if ev_list:
            ev_list[-1]["timestamp"] = (datetime.now(timezone.utc) - timedelta(seconds=10)).isoformat()
        self.db.college_assessment_attempts.update_one(
            {"_id": attempt._id},
            {"$set": {
                "proctor_anomaly_started_at": datetime.now(timezone.utc) - timedelta(seconds=7),
                "integrity_events": ev_list,
            }}
        )
        r_off2 = self.client.post(f"/teacher/exam/{attempt.id}/proctor-frame", json={"camera_off": True}).get_json()
        self.assertTrue(r_off2["warning_triggered"])
        self.assertEqual(r_off2["warning_count"], 2)

        # Submit exam -> reference photo is automatically deleted ($unset from MongoDB)
        sub = self.client.post(
            f"/teacher/exam/{attempt.id}/submit",
            json={"responses": {}},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(sub.status_code, 200)
        self.assertFalse(proctor_cv.has_reference_photo(str(attempt.id)))

        # Desktop without webcam exception (no_camera_detected=1) allows test cleanly without camera warnings
        no_cam_stu = User({
            "name": "Desktop Student",
            "email": "desktop@skillrock.test",
            "role": "student",
            "is_verified": True,
            "college": "Bansal College Of Engineering",
            "branch": "CSE",
            "year": "1st Year",
            "semester": 1,
            "hod_approval_status": "approved",
        }).save()
        self._login_session(no_cam_stu)
        nc_resp = self.client.post(f"/teacher/exam/{self.test_yr1.slug}", data={
            "student_name": no_cam_stu.name,
            "enrollment_no": "0101CS221100",
            "student_email": no_cam_stu.email,
            "semester": "1",
            "no_camera_detected": "1",
        }, follow_redirects=False)
        self.assertEqual(nc_resp.status_code, 200)
        nc_doc = self.db.college_assessment_attempts.find_one({"user_id": str(no_cam_stu.id)})
        self.assertIs(nc_doc["camera_present"], False)
        nc_frame = self.client.post(f"/teacher/exam/{nc_doc['_id']}/proctor-frame", json={"camera_off": True}).get_json()
        self.assertTrue(nc_frame["no_camera_mode"])
        self.assertTrue(nc_frame["camera_healthy"])
        self.assertFalse(nc_frame["warning_triggered"])

    def test_hod_same_college_any_branch_approval_and_aiml_canon(self):
        from routes.teacher import _canon_branch
        self.assertEqual(_canon_branch("AIML"), "ai")
        self.assertEqual(_canon_branch("AI & ML"), "ai")
        self.assertEqual(_canon_branch("CSE (AI & ML)"), "ai")
        self.assertEqual(_canon_branch("CSE AI & ML"), "ai")

        hod_aiml = User({
            "name": "HOD AIML",
            "email": "hod.aiml@bansal.test",
            "role": "hod",
            "is_hod": True,
            "is_teacher": True,
            "is_verified": True,
            "hod_college": "Bansal College Of Engineering",
            "hod_department": "AIML",
            "assigned_year": "1",
        }).save()

        stu_aiml = User({
            "name": "Student AI ML",
            "email": "stu.aiml@bansal.test",
            "role": "student",
            "is_verified": True,
            "college": "Bansal College Of Engineering",
            "branch": "AI & ML",
            "year": "1st Year",
            "academic_year_num": 1,
            "semester": 1,
            "hod_approval_status": "pending",
        }).save()

        stu_cse_same_college = User({
            "name": "Student CSE Same College",
            "email": "stu.cse@bansal.test",
            "role": "student",
            "is_verified": True,
            "college": "Bansal College Of Engineering",
            "branch": "CSE",
            "year": "1st Year",
            "academic_year_num": 1,
            "semester": 1,
            "hod_approval_status": "pending",
        }).save()

        stu_other_college = User({
            "name": "Student Other College",
            "email": "stu.other@lnct.test",
            "role": "student",
            "is_verified": True,
            "college": "LNCT Bhopal",
            "branch": "AIML",
            "year": "1st Year",
            "academic_year_num": 1,
            "semester": 1,
            "hod_approval_status": "pending",
        }).save()

        self._login_session(hod_aiml)

        r1 = self.client.post(
            f"/teacher/hod/students/{stu_aiml.id}/decision",
            data={"decision": "approve"},
            headers={"X-Requested-With": "XMLHttpRequest"},
        )
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(User.get_by_id(stu_aiml.id).hod_approval_status, "approved")

        r2 = self.client.post(
            f"/teacher/hod/students/{stu_cse_same_college.id}/decision",
            data={"decision": "approve"},
            headers={"X-Requested-With": "XMLHttpRequest"},
        )
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(User.get_by_id(stu_cse_same_college.id).hod_approval_status, "approved")

        r3 = self.client.post(
            f"/teacher/hod/students/{stu_other_college.id}/decision",
            data={"decision": "approve"},
            headers={"X-Requested-With": "XMLHttpRequest"},
        )
        self.assertEqual(r3.status_code, 403)
        self.assertEqual(User.get_by_id(stu_other_college.id).hod_approval_status, "pending")


if __name__ == "__main__":
    unittest.main()
