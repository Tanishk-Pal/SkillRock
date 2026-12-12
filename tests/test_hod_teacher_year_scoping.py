import os
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone

# Mandatory R4 isolation before importing app/config
os.environ["TESTING"] = "1"
os.environ["MONGODB_URI"] = ""

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import models.mongo as mongo_mod
from config import Config
from app import app
from models.mongo import get_db, User, normalize_assigned_year
from models.academic_assessment import (
    AcademicSubject,
    AcademicQuestion,
    CollegeAssessment,
    CollegeAssessmentAttempt,
)


class HodTeacherYearScopingTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False

    def setUp(self):
        self.client = app.test_client()
        self.db = get_db()
        User._user_cache.clear()
        User.invalidate_auth_teachers_cache()
        for col in [
            "users",
            "authorized_teachers",
            "academic_subjects",
            "academic_questions",
            "college_assessments",
            "college_assessment_attempts",
            "connections",
            "swap_requests",
        ]:
            self.db[col].delete_many({})

        self.admin = User({
            "name": "Super Admin",
            "email": "admin@yrtest.local",
            "role": "admin",
            "is_admin": True,
            "is_teacher": True,
            "is_verified": True,
        })
        self.admin.set_password("AdminPass123!")
        self.admin.save()

        self.stu_y1 = User({
            "name": "Alice YearOne",
            "email": "alice.y1@yrtest.local",
            "role": "student",
            "college": "Bansal College Of Engineering",
            "branch": "CSE",
            "year": "1st Year",
            "semester": 1,
            "hod_approval_status": "pending",
            "is_verified": True,
        })
        self.stu_y1.set_password("Pass123!")
        self.stu_y1.save()

        self.stu_y2 = User({
            "name": "Bob YearTwo",
            "email": "bob.y2@yrtest.local",
            "role": "student",
            "college": "Bansal College Of Engineering",
            "branch": "CSE",
            "year": "2nd Year",
            "semester": 3,
            "hod_approval_status": "pending",
            "is_verified": True,
        })
        self.stu_y2.set_password("Pass123!")
        self.stu_y2.save()

        self.stu_y3 = User({
            "name": "Charlie YearThree",
            "email": "charlie.y3@yrtest.local",
            "role": "student",
            "college": "Bansal College Of Engineering",
            "branch": "CSE",
            "year": "3rd Year",
            "semester": 5,
            "hod_approval_status": "approved",
            "is_verified": True,
        })
        self.stu_y3.set_password("Pass123!")
        self.stu_y3.save()

    def tearDown(self):
        User._user_cache.clear()
        User.invalidate_auth_teachers_cache()
        with self.client.session_transaction() as sess:
            sess.clear()

    def _login_as(self, user):
        User._user_cache.pop(str(user.id), None)
        with self.client.session_transaction() as sess:
            sess["_user_id"] = str(user.id)
            sess["_fresh"] = True

    # ------------------------------------------------------------------
    # R4: Isolated mongomock Verification
    # ------------------------------------------------------------------
    def test_01_r4_mongomock_isolation_enforced(self):
        self.assertTrue(Config.TESTING)
        self.assertEqual(Config.MONGODB_URI, "")
        self.assertTrue(type(mongo_mod._mongo_client).__module__.startswith("mongomock"))
        self.assertEqual(normalize_assigned_year("2"), "2")
        self.assertEqual(normalize_assigned_year("All Years"), "all")
        self.assertEqual(normalize_assigned_year(""), "")
        self.assertIsNone(normalize_assigned_year("invalid-year"))

    # ------------------------------------------------------------------
    # R1: Admin Dropdown, Redirect Pre-fill, Year Persistence & Demotion
    # ------------------------------------------------------------------
    def test_02_r1_admin_users_dropdown_and_teachers_prefill_and_year_assign(self):
        self._login_as(self.admin)

        # 1. /admin/users shows "Teacher" dropdown with (1) HOD and (2) Teacher links
        users_resp = self.client.get("/admin/users")
        self.assertEqual(users_resp.status_code, 200)
        html = users_resp.data.decode("utf-8")
        self.assertIn("(1) HOD", html)
        self.assertIn("(2) Teacher", html)
        self.assertIn("post_role=hod", html)
        self.assertIn("post_role=teacher", html)
        self.assertIn(f"user_id={self.stu_y2.id}", html)

        # 2. Clicking (1) HOD opens /admin/teachers pre-filled with user & Year selector
        prefill_resp = self.client.get(
            f"/admin/teachers?email={self.stu_y2.email}&post_role=hod&user_id={self.stu_y2.id}"
        )
        self.assertEqual(prefill_resp.status_code, 200)
        p_html = prefill_resp.data.decode("utf-8")
        self.assertIn(self.stu_y2.email, p_html)
        self.assertIn('name="assigned_year"', p_html)
        self.assertIn('value="all"', p_html)
        self.assertIn("Completing appointment for", p_html)
        self.assertRegex(p_html, r'<option value="hod"\s+selected')

        # 3. Invalid assigned_year is rejected
        bad_resp = self.client.post("/admin/teachers/assign", data={
            "email": self.stu_y2.email,
            "post_role": "hod",
            "assigned_year": "99",
        }, follow_redirects=False)
        self.assertEqual(bad_resp.status_code, 302)
        self.assertFalse(User.get_by_id(self.stu_y2.id).is_hod)

        # 4. Appointing HOD for Year 2 persists on users & authorized_teachers and grants /teacher/assessments
        assign_hod = self.client.post("/admin/teachers/assign", data={
            "email": self.stu_y2.email,
            "post_role": "hod",
            "assigned_year": "2",
            "hod_college": "Bansal College Of Engineering",
            "hod_department": "CSE",
        }, follow_redirects=True)
        self.assertEqual(assign_hod.status_code, 200)
        self.assertIn(b"Year 2", assign_hod.data)

        hod_user = User.get_by_id(self.stu_y2.id)
        self.assertTrue(hod_user.is_hod)
        self.assertTrue(hod_user.is_teacher)
        self.assertEqual(hod_user.role, "hod")
        self.assertEqual(hod_user.assigned_year, "2")
        self.assertEqual(hod_user.effective_year_scope, "2")

        auth_rec = self.db.authorized_teachers.find_one({"email": self.stu_y2.email})
        self.assertIsNotNone(auth_rec)
        self.assertTrue(auth_rec.get("is_hod"))
        self.assertEqual(auth_rec.get("assigned_year"), "2")

        # HOD can access /teacher/assessments and /admin/users?role=hod finds them
        hod_filter_resp = self.client.get("/admin/users?role=hod")
        self.assertIn(self.stu_y2.email.encode(), hod_filter_resp.data)
        self.assertIn(b"Demote", hod_filter_resp.data)

        self._login_as(hod_user)
        ws_resp = self.client.get("/teacher/assessments")
        self.assertEqual(ws_resp.status_code, 200)
        self.assertIn(b"Year 2 Scope", ws_resp.data)

        # 5. Non-admin cannot invoke /admin/teachers/assign, /admin/hods/assign, or /admin/users/<id>/toggle_teacher
        non_admin_assign = self.client.post("/admin/teachers/assign", data={
            "email": self.stu_y1.email,
            "post_role": "teacher",
            "assigned_year": "1",
        }, follow_redirects=False)
        self.assertEqual(non_admin_assign.status_code, 302)
        self.assertFalse(User.get_by_id(self.stu_y1.id).is_teacher)

        non_admin_toggle = self.client.post(f"/admin/users/{self.stu_y1.id}/toggle_teacher", follow_redirects=False)
        self.assertEqual(non_admin_toggle.status_code, 302)
        self.assertFalse(User.get_by_id(self.stu_y1.id).is_teacher)

        # 6. Admin appoints Teacher with specific Year 3, then All Years, and pre-authorized invite syncs on login
        self._login_as(self.admin)
        self.client.post("/admin/teachers/assign", data={
            "email": self.stu_y3.email,
            "post_role": "teacher",
            "assigned_year": "3",
        })
        tch_y3 = User.get_by_id(self.stu_y3.id)
        self.assertTrue(tch_y3.is_teacher)
        self.assertFalse(tch_y3.is_hod)
        self.assertEqual(tch_y3.assigned_year, "3")

        # Re-appointing HOD as Teacher clears is_hod
        self.client.post("/admin/teachers/assign", data={
            "email": self.stu_y2.email,
            "post_role": "teacher",
            "assigned_year": "all",
        })
        reappointed = User.get_by_id(self.stu_y2.id)
        self.assertTrue(reappointed.is_teacher)
        self.assertFalse(reappointed.is_hod)
        self.assertEqual(reappointed.role, "teacher")
        self.assertEqual(reappointed.assigned_year, "all")

        # Pre-authorized invite for unregistered email syncs assigned_year upon lookup
        self.client.post("/admin/teachers/assign", data={
            "email": "future.hod@yrtest.local",
            "post_role": "hod",
            "assigned_year": "4",
        })
        future_user = User({"name": "Future HOD", "email": "future.hod@yrtest.local", "role": "student"}).save()
        synced = User.get_by_id(future_user.id)
        self.assertTrue(synced.is_hod)
        self.assertTrue(synced.is_teacher)
        self.assertEqual(synced.assigned_year, "4")

        # 7. Demotion clears is_teacher, is_hod, assigned_year, and revokes /teacher/assessments access
        self.client.post(f"/admin/teachers/remove/{synced.id}")
        demoted = User.get_by_id(synced.id)
        self.assertFalse(demoted.is_teacher)
        self.assertFalse(demoted.is_hod)
        self.assertEqual(demoted.role, "student")
        self.assertEqual(demoted.assigned_year, "")
        self.assertIsNone(self.db.authorized_teachers.find_one({"email": "future.hod@yrtest.local"}))

        self._login_as(demoted)
        denied_ws = self.client.get("/teacher/assessments")
        self.assertEqual(denied_ws.status_code, 403)

    # ------------------------------------------------------------------
    # R2: Year-Scoped Teacher/HOD Workspace & HOD Teacher Creation
    # ------------------------------------------------------------------
    def test_03_r2_year_scoped_workspace_filtering_and_enforcement(self):
        # Create Year-2 HOD, Year-2 Teacher, and All-Years Teacher
        hod_y2 = User({
            "name": "HOD Year 2",
            "email": "hod.y2@yrtest.local",
            "role": "hod",
            "is_hod": True,
            "is_teacher": True,
            "assigned_year": "2",
            "hod_college": "Bansal College Of Engineering",
            "hod_department": "CSE",
        }).save()

        tch_y2 = User({
            "name": "Teacher Year 2",
            "email": "tch.y2@yrtest.local",
            "role": "teacher",
            "is_teacher": True,
            "assigned_year": "2",
        }).save()

        tch_all = User({
            "name": "Teacher All Years",
            "email": "tch.all@yrtest.local",
            "role": "teacher",
            "is_teacher": True,
            "assigned_year": "all",
        }).save()

        # Seed subjects & assessments for Year 1, Year 2, Year 3
        sub1 = AcademicSubject({"name": "Year1 Physics", "code": "PHY101", "year": "1", "semester": 1, "is_active": True}).save()
        sub2 = AcademicSubject({"name": "Year2 Algorithms", "code": "CS201", "year": "2", "semester": 3, "is_active": True}).save()
        sub3 = AcademicSubject({"name": "Year3 OS", "code": "CS301", "year": "3", "semester": 5, "is_active": True}).save()

        q1 = AcademicQuestion({"teacher_id": str(tch_y2.id), "subject_id": str(sub1.id), "subject_name": sub1.name, "question_text": "Y1 Question Hidden", "is_published": True}).save()
        q2 = AcademicQuestion({"teacher_id": str(tch_y2.id), "subject_id": str(sub2.id), "subject_name": sub2.name, "question_text": "Y2 Question Visible", "is_published": True}).save()

        now = datetime.now(timezone.utc)
        test_y1 = CollegeAssessment({
            "title": "Year 1 Midterm Exam",
            "slug": "y1-midterm-exam",
            "subject_id": str(sub1.id),
            "subject_name": sub1.name,
            "subject_code": sub1.code,
            "academic_year": "1",
            "semester": 1,
            "department": "CSE",
            "college": "Bansal College Of Engineering",
            "teacher_id": str(tch_all.id),
            "start_datetime": now,
            "end_datetime": now + timedelta(hours=2),
            "status": CollegeAssessment.STATUS_PUBLISHED,
        }).save()

        test_y2 = CollegeAssessment({
            "title": "Year 2 DSA Exam",
            "slug": "y2-dsa-exam",
            "subject_id": str(sub2.id),
            "subject_name": sub2.name,
            "subject_code": sub2.code,
            "academic_year": "2",
            "semester": 3,
            "department": "CSE",
            "college": "Bansal College Of Engineering",
            "teacher_id": str(tch_y2.id),
            "start_datetime": now,
            "end_datetime": now + timedelta(hours=2),
            "status": CollegeAssessment.STATUS_PUBLISHED,
        }).save()

        test_y3 = CollegeAssessment({
            "title": "Year 3 OS Exam",
            "slug": "y3-os-exam",
            "subject_id": str(sub3.id),
            "subject_name": sub3.name,
            "subject_code": sub3.code,
            "academic_year": "3",
            "semester": 5,
            "department": "CSE",
            "college": "Bansal College Of Engineering",
            "teacher_id": str(tch_all.id),
            "start_datetime": now,
            "end_datetime": now + timedelta(hours=2),
            "status": CollegeAssessment.STATUS_PUBLISHED,
        }).save()

        att_y1 = CollegeAssessmentAttempt({
            "assessment_id": str(test_y1.id),
            "assessment_title": test_y1.title,
            "user_id": str(self.stu_y1.id),
            "user_name": self.stu_y1.name,
            "user_email": self.stu_y1.email,
            "academic_year": "1",
            "status": CollegeAssessmentAttempt.STATUS_SUBMITTED,
        }).save()

        # Assign stu_y1's assigned_hod_id to hod_y2 to verify Year check runs BEFORE assigned_hod_id shortcut
        self.stu_y1.assigned_hod_id = str(hod_y2.id)
        self.stu_y1.save()

        # 1. Year-2 Teacher views are strictly scoped to Year 2
        self._login_as(tch_y2)
        dash = self.client.get("/teacher/assessments")
        self.assertEqual(dash.status_code, 200)
        self.assertIn(b"Year 2 DSA Exam", dash.data)
        self.assertNotIn(b"Year 1 Midterm Exam", dash.data)
        self.assertNotIn(b"Year 3 OS Exam", dash.data)
        self.assertIn(b"Bob YearTwo", dash.data)
        self.assertNotIn(b"Alice YearOne", dash.data)
        self.assertNotIn(b"Charlie YearThree", dash.data)

        q_tab = self.client.get("/teacher/assessments?tab=questions")
        self.assertIn(b"Y2 Question Visible", q_tab.data)
        self.assertNotIn(b"Y1 Question Hidden", q_tab.data)

        stu_tab = self.client.get("/teacher/assessments?tab=students")
        self.assertIn(b"Bob YearTwo", stu_tab.data)
        self.assertNotIn(b"Alice YearOne", stu_tab.data)

        # Year-2 Teacher cannot create Year-1 subject or Year-1 assessment or touch Year-1 tests/attempts
        sub_err = self.client.post("/teacher/subjects/create", json={
            "name": "Unauthorized Y1 Sub",
            "year": "1",
            "semester": 1,
        })
        self.assertEqual(sub_err.status_code, 403)

        sub_ok = self.client.post("/teacher/subjects/create", json={
            "name": "Authorized Y2 Sub",
            "year": "2",
            "semester": 4,
        })
        self.assertEqual(sub_ok.status_code, 200)

        create_get = self.client.get("/teacher/assessments/create")
        self.assertEqual(create_get.status_code, 200)
        self.assertIn(b"Year2 Algorithms", create_get.data)
        self.assertNotIn(b"Year1 Physics", create_get.data)
        self.assertNotIn(b"Year3 OS", create_get.data)

        create_y1_post = self.client.post("/teacher/assessments/create", data={
            "title": "Illegal Y1 Test",
            "subject_id": str(sub1.id),
            "academic_year": "1",
            "semester": "1",
        })
        self.assertEqual(create_y1_post.status_code, 403)

        self.assertEqual(self.client.get(f"/teacher/assessments/{test_y1.id}/edit").status_code, 403)
        self.assertEqual(self.client.post(f"/teacher/assessments/{test_y1.id}/delete").status_code, 403)
        self.assertEqual(self.client.post(f"/teacher/assessments/{test_y1.id}/publish-results").status_code, 403)
        self.assertEqual(self.client.get(f"/teacher/assessments/{test_y1.id}/export-csv").status_code, 403)
        self.assertEqual(self.client.get(f"/teacher/attempts/{att_y1.id}/grade").status_code, 403)

        # 2. Year-2 HOD views are scoped to Year 2 (including teacher's Year 2 test & Year 2 approvals)
        self._login_as(hod_y2)
        hod_dash = self.client.get("/teacher/assessments?tab=approvals")
        self.assertEqual(hod_dash.status_code, 200)
        self.assertIn(b"Bob YearTwo", hod_dash.data)
        self.assertNotIn(b"Alice YearOne", hod_dash.data)

        # Approving Year-1 student is blocked even though assigned_hod_id matched
        self.client.post(f"/teacher/hod/students/{self.stu_y1.id}/decision", data={"decision": "approve"})
        self.assertEqual(User.get_by_id(self.stu_y1.id).hod_approval_status, "pending")

        # Approving Year-2 student succeeds
        self.client.post(f"/teacher/hod/students/{self.stu_y2.id}/decision", data={"decision": "approve"})
        self.assertEqual(User.get_by_id(self.stu_y2.id).hod_approval_status, "approved")

        # 3. All-Years Teacher & Admin retain access across all Years
        self._login_as(tch_all)
        all_dash = self.client.get("/teacher/assessments")
        self.assertEqual(all_dash.status_code, 200)
        self.assertIn(b"Year 1 Midterm Exam", all_dash.data)
        self.assertIn(b"Year 3 OS Exam", all_dash.data)
        self.assertIn(b"Alice YearOne", all_dash.data)

        self._login_as(self.admin)
        adm_dash = self.client.get("/teacher/assessments")
        self.assertEqual(adm_dash.status_code, 200)
        self.assertIn(b"Year 1 Midterm Exam", adm_dash.data)
        self.assertIn(b"Year 2 DSA Exam", adm_dash.data)
        self.assertIn(b"Year 3 OS Exam", adm_dash.data)

    def test_04_r2_hod_create_and_promote_teacher_and_rbac(self):
        hod_y2 = User({
            "name": "HOD Year 2",
            "email": "hod2@yrtest.local",
            "role": "hod",
            "is_hod": True,
            "is_teacher": True,
            "assigned_year": "2",
            "hod_college": "Bansal College Of Engineering",
            "hod_department": "CSE",
        }).save()

        other_hod = User({
            "name": "Other HOD",
            "email": "hod3@yrtest.local",
            "role": "hod",
            "is_hod": True,
            "is_teacher": True,
            "assigned_year": "3",
        }).save()

        # 1. Student and regular Teacher MUST be denied (HTTP 403)
        self._login_as(self.stu_y1)
        self.assertEqual(
            self.client.post("/teacher/hod/teachers/create", data={"email": "x@yrtest.local"}).status_code,
            403,
        )

        reg_teacher = User({
            "name": "Regular Teacher",
            "email": "reg.tch@yrtest.local",
            "role": "teacher",
            "is_teacher": True,
            "assigned_year": "2",
        }).save()
        self._login_as(reg_teacher)
        self.assertEqual(
            self.client.post("/teacher/hod/teachers/create", data={"email": "x@yrtest.local"}).status_code,
            403,
        )

        # 2. HOD sees Faculty & Teachers tab and promotes an existing student at HOD's assigned Year (2)
        self._login_as(hod_y2)
        tab_resp = self.client.get("/teacher/assessments?tab=teachers")
        self.assertEqual(tab_resp.status_code, 200)
        self.assertIn(b"Create / Promote Faculty Teacher", tab_resp.data)

        prom_resp = self.client.post("/teacher/hod/teachers/create", data={
            "email": self.stu_y2.email,
            "teacher_title": "Y2 Lab Faculty",
        }, follow_redirects=False)
        self.assertEqual(prom_resp.status_code, 302)

        promoted = User.get_by_id(self.stu_y2.id)
        self.assertTrue(promoted.is_teacher)
        self.assertFalse(promoted.is_hod)
        self.assertEqual(promoted.role, "teacher")
        self.assertEqual(promoted.assigned_year, "2")
        self.assertIsNotNone(self.db.authorized_teachers.find_one({"email": self.stu_y2.email, "assigned_year": "2"}))

        # 3. HOD creates a brand new Teacher account at Year 2
        create_new = self.client.post("/teacher/hod/teachers/create", data={
            "email": "brandnew.tch@yrtest.local",
            "name": "Prof. New Teacher",
            "password": "NewPass123!",
            "teacher_title": "Assistant Professor",
        }, follow_redirects=False)
        self.assertEqual(create_new.status_code, 302)

        new_tch = User.get_by_email("brandnew.tch@yrtest.local")
        self.assertIsNotNone(new_tch)
        self.assertTrue(new_tch.is_teacher)
        self.assertEqual(new_tch.assigned_year, "2")

        # 4. Year-2 HOD cannot appoint Teacher for Year 1 or Year 3 (HTTP 403)
        out_scope = self.client.post("/teacher/hod/teachers/create", data={
            "email": self.stu_y1.email,
            "assigned_year": "1",
        })
        self.assertEqual(out_scope.status_code, 403)

        # 5. HOD cannot overwrite Admin or another HOD (HTTP 403)
        self.assertEqual(
            self.client.post("/teacher/hod/teachers/create", data={"email": self.admin.email}).status_code,
            403,
        )
        self.assertTrue(User.get_by_id(self.admin.id).is_admin)

        self.assertEqual(
            self.client.post("/teacher/hod/teachers/create", data={"email": other_hod.email}).status_code,
            403,
        )
        self.assertTrue(User.get_by_id(other_hod.id).is_hod)

        # 6. Newly created Teacher gets /teacher/assessments access (Year 2 scoped)
        self._login_as(new_tch)
        new_ws = self.client.get("/teacher/assessments")
        self.assertEqual(new_ws.status_code, 200)
        self.assertIn(b"Year 2 Scope", new_ws.data)

    # ------------------------------------------------------------------
    # R3: Skill Exchange (/discover) HOD "Teacher" Button & Badges
    # ------------------------------------------------------------------
    def test_05_r3_discover_hod_promote_teacher_and_role_badges(self):
        hod_y2 = User({
            "name": "HOD SkillExchange",
            "email": "hod.disc@yrtest.local",
            "role": "hod",
            "is_hod": True,
            "is_teacher": True,
            "assigned_year": "2",
            "hod_college": "Bansal College Of Engineering",
            "hod_department": "CSE",
        }).save()

        existing_teacher = User({
            "name": "Existing Teacher Peer",
            "email": "existing.tch@yrtest.local",
            "role": "teacher",
            "is_teacher": True,
            "assigned_year": "2",
        }).save()

        existing_hod = User({
            "name": "Existing HOD Peer",
            "email": "existing.hod@yrtest.local",
            "role": "hod",
            "is_hod": True,
            "is_teacher": True,
            "assigned_year": "3",
        }).save()

        # 1. HOD visits /discover -> sees "Teacher" promotion button on eligible student,
        #    and non-clickable role badges on existing Teacher, HOD, and Admin.
        self._login_as(hod_y2)
        disc_resp = self.client.get("/discover")
        self.assertEqual(disc_resp.status_code, 200)
        html = disc_resp.data.decode("utf-8")

        self.assertIn(f'data-user-id="{self.stu_y1.id}"', html)
        self.assertIn("btn-hod-promote-teacher", html)
        self.assertIn(f'handleHodDemoteTeacher(this, \'{existing_teacher.id}\')', html)
        self.assertNotIn(f'handleHodPromoteTeacher(this, \'{existing_teacher.id}\')', html)
        self.assertNotIn(f'data-user-id="{existing_hod.id}"', html)
        self.assertNotIn(f'data-user-id="{self.admin.id}"', html)
        self.assertIn("btn-hod-demote-teacher", html)
        self.assertIn("role-badge-hod", html)
        self.assertIn("role-badge-admin", html)

        # 2. HOD promotes eligible student via /discover/promote-teacher/<user_id>
        prom_resp = self.client.post(
            f"/discover/promote-teacher/{self.stu_y1.id}",
            headers={"X-Requested-With": "XMLHttpRequest"},
        )
        self.assertEqual(prom_resp.status_code, 200)
        payload = prom_resp.get_json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["role_badge"], "Teacher")
        self.assertEqual(payload["assigned_year"], "2")

        promoted = User.get_by_id(self.stu_y1.id)
        self.assertTrue(promoted.is_teacher)
        self.assertFalse(promoted.is_hod)
        self.assertEqual(promoted.role, "teacher")
        self.assertEqual(promoted.assigned_year, "2")
        self.assertIsNotNone(self.db.authorized_teachers.find_one({"email": self.stu_y1.email, "assigned_year": "2"}))

        # Re-loading /discover shows red Demote button (not Teacher promotion button) for promoted user
        disc_after = self.client.get("/discover").data.decode("utf-8")
        self.assertIn("btn-hod-demote-teacher", disc_after)
        self.assertIn(f'onclick="handleHodDemoteTeacher(this, \'{self.stu_y1.id}\')"', disc_after)

        # 3. HOD cannot overwrite Admin, HOD, or existing Teacher via /discover endpoint
        for protected in (self.admin, existing_hod, existing_teacher):
            r = self.client.post(
                f"/discover/promote-teacher/{protected.id}",
                headers={"X-Requested-With": "XMLHttpRequest"},
            )
            self.assertEqual(r.status_code, 400)

        # 4. Promoted user gains /teacher/assessments access (scoped to Year 2)
        self._login_as(promoted)
        ws_resp = self.client.get("/teacher/assessments")
        self.assertEqual(ws_resp.status_code, 200)
        self.assertIn(b"Year 2 Scope", ws_resp.data)

        # 5. Non-HOD sessions (Student, regular Teacher, non-HOD Admin) do NOT see the button and get HTTP 403
        for non_hod in (self.stu_y3, promoted, self.admin):
            self._login_as(non_hod)
            d_html = self.client.get("/discover").data.decode("utf-8")
            self.assertNotIn("btn-hod-promote-teacher", d_html)
            forbidden = self.client.post(
                f"/discover/promote-teacher/{self.stu_y2.id}",
                headers={"X-Requested-With": "XMLHttpRequest"},
            )
            self.assertEqual(forbidden.status_code, 403)
            self.assertFalse(User.get_by_id(self.stu_y2.id).is_teacher)

    def test_06_hod_students_tab_approvals_demote_and_profile_cache(self):
        hod_y2 = User({
            "name": "HOD Year 2",
            "email": "hod.sudeesh@yrtest.local",
            "role": "hod",
            "is_hod": True,
            "is_teacher": True,
            "assigned_year": "2",
            "hod_college": "All",
            "hod_department": "CSE",
        }).save()

        # Student with "Computer science" (alias for CSE) & Pending status in Year 2
        stu_cs = User({
            "name": "Kamna CS",
            "email": "kamna.cs@yrtest.local",
            "role": "student",
            "college": "Bansal College Of Engineering",
            "branch": "Computer science",
            "year": "2nd Year",
            "semester": 3,
            "hod_approval_status": "pending",
        }).save()

        self._login_as(hod_y2)
        # 1. Both ?tab=students and ?tab=approvals show Accept/Reject buttons for Kamna
        for tab in ("students", "approvals"):
            resp = self.client.get(f"/teacher/assessments?tab={tab}")
            self.assertEqual(resp.status_code, 200)
            self.assertIn(b"Kamna CS", resp.data)
            self.assertIn(b"Accept", resp.data)
            self.assertIn(b"Reject", resp.data)

        # Approving from ?tab=students redirects back to ?tab=students and updates status
        dec = self.client.post(f"/teacher/hod/students/{stu_cs.id}/decision", data={
            "decision": "approve",
            "next_tab": "students",
        }, follow_redirects=False)
        self.assertEqual(dec.status_code, 302)
        self.assertIn("tab=students", dec.location)
        self.assertEqual(User.get_by_id(stu_cs.id).hod_approval_status, "approved")

        # 2. HOD promotes stu_y2 via /discover, then demotes via /discover/demote-teacher/<id>
        p_resp = self.client.post(f"/discover/promote-teacher/{self.stu_y2.id}", headers={"X-Requested-With": "XMLHttpRequest"})
        self.assertEqual(p_resp.status_code, 200)
        self.assertTrue(User.get_by_id(self.stu_y2.id).is_teacher)

        d_resp = self.client.post(f"/discover/demote-teacher/{self.stu_y2.id}", headers={"X-Requested-With": "XMLHttpRequest"})
        self.assertEqual(d_resp.status_code, 200)
        self.assertFalse(User.get_by_id(self.stu_y2.id).is_teacher)
        self.assertEqual(User.get_by_id(self.stu_y2.id).role, "student")

        # 3. Profile page loads cleanly with cached skills & O(1) auth map
        self._login_as(self.stu_y1)
        prof_resp = self.client.get("/profile")
        self.assertEqual(prof_resp.status_code, 200)


if __name__ == "__main__":
    unittest.main()
