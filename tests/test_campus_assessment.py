# -*- coding: utf-8 -*-
import os
os.environ["MONGODB_URI"] = ""

"""
SkillRock — Automated Unit Test Suite for Campus Assessment Platform
Tests Teacher Role Management, RBAC Security Gates, 4-Year Academic Curriculum,
Multi-Step Test Creation, Configurable Anti-Cheat Proctoring, Autosave,
and Evaluation Engine.
"""

import unittest
from datetime import datetime, timezone, timedelta
from app import create_app
from config import Config
from models.mongo import get_db, User
from models.academic_assessment import (
    AcademicSubject, AcademicQuestion, CollegeAssessment, CollegeAssessmentAttempt, seed_default_academic_curriculum
)

class TestCampusAssessmentConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    LOGIN_DISABLED = False

class TestCampusAssessmentSystem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TestCampusAssessmentConfig.TESTING = True
        TestCampusAssessmentConfig.WTF_CSRF_ENABLED = False
        cls.app = create_app(TestCampusAssessmentConfig)
        cls.app.config["TESTING"] = True
        cls.client = cls.app.test_client()
        cls.db = get_db()

    def setUp(self):
        # 1. Clean test data
        self.db.users.delete_many({"email": {"$regex": r"@campus\.test$"}})
        self.db.academic_subjects.delete_many({"department": "Test Department"})
        self.db.college_assessments.delete_many({"class_section": "Test Section"})
        self.db.college_assessment_attempts.delete_many({"user_email": {"$regex": r"@campus\.test$"}})

        # 2. Create Student User
        self.student = User({
            "name": "Rohan Student",
            "email": "rohan.student@campus.test",
            "role": "student",
            "is_teacher": False,
            "hod_approval_status": "approved",
            "college": "IIT Delhi",
            "branch": "",
            "year": ""
        })
        self.student.set_password("StudentPass123!")
        self.student.save()

        # 3. Create Teacher User
        self.teacher = User({
            "name": "Prof. Alok Sharma",
            "email": "prof.sharma@campus.test",
            "role": "teacher",
            "is_teacher": True,
            "teacher_title": "Associate Professor",
            "college": "IIT Delhi",
            "branch": "CSE"
        })
        self.teacher.set_password("TeacherPass123!")
        self.teacher.save()

        # 4. Create Admin User
        self.admin = User({
            "name": "Super Admin",
            "email": "admin@campus.test",
            "role": "admin",
            "is_admin": True,
            "is_teacher": True
        })
        self.admin.set_password("AdminPass123!")
        self.admin.save()

        # 5. Create Test Subject
        self.subject = AcademicSubject({
            "name": "Data Structures & Algorithms Test",
            "code": "CS201-TEST",
            "year": "2",
            "semester": 3,
            "department": "Test Department",
            "teacher_ids": [str(self.teacher.id)],
            "teacher_name": self.teacher.name,
            "is_active": True
        }).save()

        # 6. Create Questions in Question Bank
        self.q1_mcq = AcademicQuestion({
            "subject_id": str(self.subject.id),
            "subject_name": self.subject.name,
            "teacher_id": str(self.teacher.id),
            "question_text": "What is the worst-case lookup time for a hash table with chaining?",
            "question_type": AcademicQuestion.TYPE_MCQ,
            "marks": 2.0,
            "options": [
                {"id": "opt_1", "text": "O(1)"},
                {"id": "opt_2", "text": "O(n)"},
                {"id": "opt_3", "text": "O(log n)"}
            ],
            "correct_answers": ["opt_2"],
            "explanation": "If all keys hash to the same bucket, the lookup degrades to linear O(n)."
        }).save()

        self.q2_coding = AcademicQuestion({
            "subject_id": str(self.subject.id),
            "subject_name": self.subject.name,
            "teacher_id": str(self.teacher.id),
            "question_text": "Write Python code that prints the square of input integer.",
            "question_type": AcademicQuestion.TYPE_CODING,
            "marks": 5.0,
            "coding_hidden_test_cases": [
                {"input": "4", "output": "16"},
                {"input": "5", "output": "25"}
            ]
        }).save()

        # 7. Create Test Assessment
        now = datetime.now(timezone.utc)
        self.assessment = CollegeAssessment({
            "title": "Unit Test 1: Advanced Data Structures",
            "slug": "unit-test-1-dsa-test",
            "subject_id": str(self.subject.id),
            "subject_name": self.subject.name,
            "subject_code": self.subject.code,
            "academic_year": "2",
            "semester": 3,
            "department": "Test Department",
            "class_section": "Test Section",
            "assessment_type": "Unit Test",
            "teacher_id": str(self.teacher.id),
            "teacher_name": self.teacher.name,
            "duration_minutes": 30,
            "total_marks": 7.0,
            "passing_marks": 3.0,
            "start_datetime": now - timedelta(hours=1),
            "end_datetime": now + timedelta(days=2),
            "status": CollegeAssessment.STATUS_PUBLISHED,
            "result_published": True,
            "question_ids": [self.q1_mcq.id, self.q2_coding.id],
            "integrity_settings": {
                "preset": "standard",
                "tab_switch_monitoring": True,
                "copy_paste_monitoring": True,
                "max_warnings": 3
            }
        }).save()

    def tearDown(self):
        self._logout()
        self.db.users.delete_many({"email": {"$regex": r"@campus\.test$"}})
        self.db.academic_subjects.delete_many({"department": "Test Department"})
        self.db.college_assessments.delete_many({"class_section": "Test Section"})
        self.db.college_assessment_attempts.delete_many({"user_email": {"$regex": r"@campus\.test$"}})

    def _login_as(self, user):
        """Helper to establish deterministic authenticated session."""
        with self.client.session_transaction() as sess:
            sess["_user_id"] = str(user.id)
            sess["_fresh"] = True

    def _logout(self):
        """Helper to clear session."""
        with self.client.session_transaction() as sess:
            sess.clear()

    # --------------------------------------------------------------------------
    # 1. RBAC & Security Gates
    # --------------------------------------------------------------------------
    def test_teacher_role_security_gates(self):
        # Student cannot access /teacher/assessments -> MUST receive 403 Forbidden
        self._login_as(self.student)
        res_student = self.client.get("/teacher/assessments")
        self.assertEqual(res_student.status_code, 403)

        # Teacher CAN access /teacher/assessments -> 200 OK
        self._login_as(self.teacher)
        res_teacher = self.client.get("/teacher/assessments")
        self.assertEqual(res_teacher.status_code, 200)
        self.assertIn(b"Teacher Workspace", res_teacher.data)

        # Admin CAN access /teacher/assessments -> 200 OK
        self._login_as(self.admin)
        res_admin = self.client.get("/teacher/assessments")
        self.assertEqual(res_admin.status_code, 200)

    # --------------------------------------------------------------------------
    # 2. Admin Role Management (Assign & Revoke Teacher)
    # --------------------------------------------------------------------------
    def test_admin_teacher_promotion_and_demotion(self):
        self._login_as(self.admin)

        # Promote student to Teacher
        res_promote = self.client.post(f"/admin/users/{self.student.id}/toggle_teacher", follow_redirects=True)
        self.assertEqual(res_promote.status_code, 200)

        updated_student = User.get_by_id(self.student.id)
        self.assertTrue(updated_student.is_teacher)
        self.assertEqual(updated_student.role, "teacher")

        # Demote back to student
        res_demote = self.client.post(f"/admin/teachers/remove/{self.student.id}", follow_redirects=True)
        self.assertEqual(res_demote.status_code, 200)

        demoted_student = User.get_by_id(self.student.id)
        self.assertFalse(demoted_student.is_teacher)
        self.assertEqual(demoted_student.role, "student")

    # --------------------------------------------------------------------------
    # 3. Student Test Series Landing Page (4 Years + Curriculum)
    # --------------------------------------------------------------------------
    def test_student_test_series_academic_curriculum(self):
        # Open /test-series as student
        self._login_as(self.student)
        res = self.client.get("/test-series?year=2")
        self.assertEqual(res.status_code, 200)

        # Check 4 Year Cards are present
        self.assertIn(b"First Year", res.data)
        self.assertIn(b"Second Year", res.data)
        self.assertIn(b"Third Year", res.data)
        self.assertIn(b"Fourth Year", res.data)

        # Check academic subject is loaded
        self.assertIn(b"CS201-TEST", res.data)
        self.assertIn(b"Unit Test 1: Advanced Data Structures", res.data)

        # Check existing Placement Test Series below is preserved
        self.assertIn(b"Campus Placement Preparation", res.data)

    # --------------------------------------------------------------------------
    # 4. Exam Runtime: Autosave, Anti-Cheat & Automatic Evaluation
    # --------------------------------------------------------------------------
    def test_exam_runtime_autosave_and_evaluation(self):
        self._login_as(self.student)

        # 1. Take Assessment
        # Visiting for first time renders student identity verification gate
        res_gate = self.client.get(f"/teacher/exam/{self.assessment.slug}")
        self.assertEqual(res_gate.status_code, 200)
        self.assertIn(b"Candidate Identification Details", res_gate.data)

        # Confirm credentials to commence examination room
        res_start = self.client.post(f"/teacher/exam/{self.assessment.slug}", data={
            "student_name": self.student.name,
            "enrollment_no": "ENR-TEST-001",
            "student_email": self.student.email,
            "semester": "3"
        })
        self.assertEqual(res_start.status_code, 200)
        self.assertIn(b"SkillRock Academic Portal", res_start.data)

        # Retrieve newly created attempt
        attempt = CollegeAssessmentAttempt.get_active_attempt(self.student.id, self.assessment.id)
        self.assertIsNotNone(attempt)
        self.assertEqual(attempt.status, CollegeAssessmentAttempt.STATUS_IN_PROGRESS)
        self.assertGreater(attempt.remaining_seconds, 0)

        # 2. Autosave Answer for MCQ (q1)
        res_save = self.client.post(f"/teacher/exam/{attempt.id}/save-answer", json={
            "question_id": self.q1_mcq.id,
            "answer": "opt_2",
            "marked_for_review": False
        })
        self.assertEqual(res_save.status_code, 200)
        data = res_save.get_json()
        self.assertTrue(data["success"])

        # 3. Anti-Cheat Integrity Warning Event
        res_warn = self.client.post(f"/teacher/exam/{attempt.id}/integrity-event", json={
            "event_type": "tab_switch",
            "details": "User switched browser tab during examination"
        })
        self.assertEqual(res_warn.status_code, 200)
        warn_data = res_warn.get_json()
        self.assertTrue(warn_data["recorded"])
        self.assertEqual(warn_data["warning_count"], 1)

        # 4. Submit Examination
        res_submit = self.client.post(f"/teacher/exam/{attempt.id}/submit", follow_redirects=True)
        self.assertEqual(res_submit.status_code, 200)

        evaluated_attempt = CollegeAssessmentAttempt.get_by_id(attempt.id)
        self.assertIn(evaluated_attempt.status, [CollegeAssessmentAttempt.STATUS_SUBMITTED, CollegeAssessmentAttempt.STATUS_EVALUATED])
        # q1 was correct ("opt_2"), marks=2.0
        self.assertGreaterEqual(evaluated_attempt.score, 2.0)
        self.assertEqual(evaluated_attempt.warning_count, 1)

    # --------------------------------------------------------------------------
    # 5. Teacher Grading Adjustment & Audit Trail
    # --------------------------------------------------------------------------
    def test_teacher_grading_adjustment_audit_trail(self):
        # Create an attempt to grade
        attempt = CollegeAssessmentAttempt({
            "user_id": str(self.student.id),
            "user_name": self.student.name,
            "user_email": self.student.email,
            "assessment_id": str(self.assessment.id),
            "assessment_title": self.assessment.title,
            "subject_id": str(self.subject.id),
            "status": CollegeAssessmentAttempt.STATUS_SUBMITTED,
            "score": 2.0,
            "max_score": 7.0,
            "percentage": 28.57,
            "needs_manual_review": True
        }).save()

        # Teacher logs in and modifies grade
        self._login_as(self.teacher)
        res_grade = self.client.post(f"/teacher/attempts/{attempt.id}/grade", data={
            "total_score": "5.5",
            "teacher_feedback": "Excellent derivation in subjective steps."
        }, follow_redirects=True)
        self.assertEqual(res_grade.status_code, 200)

        updated_att = CollegeAssessmentAttempt.get_by_id(attempt.id)
        self.assertEqual(updated_att.score, 5.5)
        self.assertEqual(updated_att.status, CollegeAssessmentAttempt.STATUS_EVALUATED)
        self.assertIn("Excellent derivation", updated_att.teacher_feedback)
        self.assertEqual(len(updated_att.grade_audit_trail), 1)
        self.assertEqual(updated_att.grade_audit_trail[0]["old_score"], 2.0)
        self.assertEqual(updated_att.grade_audit_trail[0]["new_score"], 5.5)

    # --------------------------------------------------------------------------
    # 6. Manual Custom Subject Creation (Any Semester and Year)
    # --------------------------------------------------------------------------
    def test_manual_custom_subject_creation(self):
        self._login_as(self.teacher)

        # AJAX JSON creation
        res = self.client.post("/teacher/subjects/create", json={
            "name": "Cloud Native & Microservices",
            "code": "CS308",
            "year": "3",
            "semester": 6,
            "department": "Computer Science & Engineering",
            "description": "Docker, Kubernetes, and Distributed Systems"
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["subject"]["name"], "Cloud Native & Microservices")
        self.assertEqual(data["subject"]["year"], "3")
        self.assertEqual(data["subject"]["semester"], 6)

        # Verify persisted in database
        sub = AcademicSubject.get_by_id(data["subject"]["id"])
        self.assertIsNotNone(sub)
        self.assertEqual(sub.code, "CS308")
        self.assertEqual(sub.semester, 6)

    # --------------------------------------------------------------------------
    # 7. Easy Question Bank Creation (MCQ Radio Selector & Paragraph Mode)
    # --------------------------------------------------------------------------
    def test_question_bank_mcq_and_paragraph(self):
        self._login_as(self.teacher)

        # 1. Create MCQ Quiz with radio-option index (e.g. option 2 correct, index 1)
        res_mcq = self.client.post("/teacher/questions/create", data={
            "subject_id": str(self.subject.id),
            "topic": "Graph Algorithms",
            "question_type": "mcq",
            "question_text": "What is the time complexity of Dijkstra with Min-Heap?",
            "marks": "3.0",
            "option_text": ["O(V^2)", "O((V+E) log V)", "O(V*E)", "O(E log E)"],
            "correct_option_index": "1",
            "is_ajax": "1"
        })
        self.assertEqual(res_mcq.status_code, 200)
        mcq_data = res_mcq.get_json()
        self.assertTrue(mcq_data["success"])
        q_mcq = AcademicQuestion.get_by_id(mcq_data["question"]["id"])
        self.assertIsNotNone(q_mcq)
        self.assertEqual(q_mcq.correct_answers, ["opt_2"])
        self.assertEqual(len(q_mcq.options), 4)

        # 2. Create Paragraph / Descriptive Question (no options, with rubric)
        res_para = self.client.post("/teacher/questions/create", data={
            "subject_id": str(self.subject.id),
            "topic": "System Design",
            "question_type": "paragraph",
            "question_text": "Explain the CAP theorem and trade-offs between consistency and availability in partition networks.",
            "marks": "5.0",
            "evaluation_rubric": "Define Consistency, Availability, Partition Tolerance; give DynamoDB and Spanner examples.",
            "is_ajax": "1"
        })
        self.assertEqual(res_para.status_code, 200)
        para_data = res_para.get_json()
        self.assertTrue(para_data["success"])
        q_para = AcademicQuestion.get_by_id(para_data["question"]["id"])
        self.assertIsNotNone(q_para)
        self.assertEqual(q_para.question_type, "paragraph")
        self.assertEqual(len(q_para.options), 0)
        self.assertIn("DynamoDB and Spanner", q_para.evaluation_rubric)

    # --------------------------------------------------------------------------
    # 8. Highlighted Published Tests on /test-series
    # --------------------------------------------------------------------------
    def test_highlighted_published_tests_on_test_series(self):
        # Teacher publishes assessment with results not yet published
        self.assessment.status = CollegeAssessment.STATUS_PUBLISHED
        self.assessment.result_published = False
        self.assessment.save()

        # Student visits /test-series
        self._login_as(self.student)
        res = self.client.get("/test-series")
        self.assertEqual(res.status_code, 200)
        html = res.get_data(as_text=True)

        # Highlighted section must be visible with test title and CTA
        self.assertIn("Live Faculty Tests", html)
        self.assertIn(self.assessment.title, html)
        self.assertIn("Start Test Now", html)

    # --------------------------------------------------------------------------
    # 9. Student Report Document (Name, Semester, Enrollment, Subject, Marks) + WhatsApp
    # --------------------------------------------------------------------------
    def test_student_document_export_csv_and_whatsapp(self):
        # Create an attempt with roll number and semester
        att = CollegeAssessmentAttempt({
            "user_id": str(self.student.id),
            "user_name": self.student.name,
            "user_email": self.student.email,
            "roll_number": "ENR-2026-CS104",
            "enrollment": "ENR-2026-CS104",
            "semester": 2,
            "assessment_id": str(self.assessment.id),
            "assessment_title": self.assessment.title,
            "subject_id": str(self.subject.id),
            "subject_name": self.subject.name,
            "status": CollegeAssessmentAttempt.STATUS_SUBMITTED,
            "score": 25.5,
            "max_score": 30.0,
            "percentage": 85.0,
            "is_passed": True,
            "submitted_at": datetime.now(timezone.utc)
        }).save()

        self._login_as(self.teacher)

        # 1. Test CSV/Excel Export
        res_csv = self.client.get(f"/teacher/assessments/{self.assessment.id}/export-csv")
        self.assertEqual(res_csv.status_code, 200)
        self.assertIn("text/csv", res_csv.content_type)
        content = res_csv.get_data(as_text=True)

        # Verify UTF-8 BOM for Microsoft Excel
        self.assertTrue(content.startswith("\ufeff"))
        # Verify required header format: Name, Semester, Enrollment, Subject, Marks
        self.assertIn("Name,Semester,Enrollment,Subject,Marks", content)
        # Verify student record in exact requested columns
        self.assertIn("Rohan Student", content)
        self.assertIn("ENR-2026-CS104", content)
        self.assertIn("25.5", content)

        # 2. Test WhatsApp Summary Share
        res_wa = self.client.get(f"/teacher/assessments/{self.assessment.id}/whatsapp-share")
        self.assertEqual(res_wa.status_code, 302)
        location = res_wa.headers["Location"]
        self.assertTrue(location.startswith("https://api.whatsapp.com/send?text="))
        self.assertIn("SkillRock", location)
        self.assertIn("Performance", location)

    # --------------------------------------------------------------------------
    # 10. Google Forms Style Question Paper Creation & Edit Route
    # --------------------------------------------------------------------------
    def test_google_forms_question_paper_creation_and_edit(self):
        self._login_as(self.teacher)
        import json

        custom_questions = [
            {
                "id": "q_custom_1",
                "question_type": "mcq",
                "question_text": "What does ACID stand for in DBMS?",
                "marks": 2.0,
                "options": [
                    {"id": "opt_1", "text": "Atomicity, Consistency, Isolation, Durability"},
                    {"id": "opt_2", "text": "Array, Class, Interface, Delegation"}
                ],
                "correct_answers": ["opt_1"],
                "explanation": "ACID properties guarantee database transaction reliability."
            },
            {
                "id": "q_custom_2",
                "question_type": "paragraph",
                "question_text": "Explain B-Trees vs B+ Trees with indexing use-cases.",
                "marks": 5.0,
                "options": [],
                "correct_answers": [],
                "evaluation_rubric": "Define B-Tree internal nodes holding keys vs B+ Trees with all keys in leaves linked."
            }
        ]

        # 1. Create Assessment with Google Forms questions
        res_create = self.client.post("/teacher/assessments/create", data={
            "title": "DBMS Google Forms Style Exam",
            "subject_id": str(self.subject.id),
            "academic_year": "2",
            "semester": "3",
            "department": "Test Department",
            "class_section": "Test Section",
            "assessment_type": "Internal Assessment",
            "duration_minutes": "40",
            "total_marks": "7.0",
            "passing_marks": "3.0",
            "exam_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "start_time": "09:00",
            "end_time": "23:59",
            "max_attempts": "1",
            "status": "published",
            "integrity_preset": "standard",
            "fullscreen_monitoring": "on",
            "tab_switch_monitoring": "on",
            "questions_json": json.dumps(custom_questions)
        }, follow_redirects=True)
        self.assertEqual(res_create.status_code, 200)

        created = CollegeAssessment.find_all({"title": "DBMS Google Forms Style Exam"})
        self.assertTrue(len(created) > 0)
        exam = created[0]
        self.assertEqual(len(exam.questions_data), 2)
        qs = exam.questions
        self.assertEqual(len(qs), 2)
        self.assertEqual(qs[0].question_type, "mcq")
        self.assertEqual(qs[0].correct_answers, ["opt_1"])
        self.assertEqual(qs[1].question_type, "paragraph")

        # 2. Check Edit GET Route loads properly
        res_edit_get = self.client.get(f"/teacher/assessments/{exam.id}/edit")
        self.assertEqual(res_edit_get.status_code, 200)
        html_edit = res_edit_get.get_data(as_text=True)
        self.assertIn("Edit Examination: DBMS Google Forms Style Exam", html_edit)
        self.assertIn("Build Examination Question Paper", html_edit)

        # 3. Check Edit POST Route updates questions and details
        custom_questions[0]["marks"] = 4.0
        res_edit_post = self.client.post(f"/teacher/assessments/{exam.id}/edit", data={
            "title": "DBMS Google Forms Style Exam (Revised)",
            "subject_id": str(self.subject.id),
            "academic_year": "2",
            "semester": "3",
            "department": "Test Department",
            "class_section": "Test Section",
            "assessment_type": "Internal Assessment",
            "duration_minutes": "50",
            "total_marks": "9.0",
            "passing_marks": "4.0",
            "exam_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "start_time": "10:00",
            "end_time": "23:59",
            "max_attempts": "1",
            "status": "published",
            "integrity_preset": "strict",
            "questions_json": json.dumps(custom_questions)
        }, follow_redirects=True)
        self.assertEqual(res_edit_post.status_code, 200)

        updated_exam = CollegeAssessment.get_by_id(exam.id)
        self.assertEqual(updated_exam.title, "DBMS Google Forms Style Exam (Revised)")
        self.assertEqual(updated_exam.duration_minutes, 50)
        self.assertEqual(updated_exam.questions[0].marks, 4.0)

        # 4. Check dashboard has Edit button
        res_dash = self.client.get("/teacher/assessments?tab=tests")
        self.assertEqual(res_dash.status_code, 200)
        dash_html = res_dash.get_data(as_text=True)
        self.assertIn(f"/teacher/assessments/{exam.id}/edit", dash_html)
        self.assertIn("Edit", dash_html)

    # --------------------------------------------------------------------------
    # 11. IST Timezone Schedule & "Live" Status
    # --------------------------------------------------------------------------
    def test_ist_schedule_and_live_status(self):
        from models.academic_assessment import IST
        now_ist = datetime.now(IST)
        start_ist_time = (now_ist - timedelta(minutes=10)).strftime("%H:%M")
        end_ist_time = (now_ist + timedelta(hours=2)).strftime("%H:%M")
        date_ist_str = now_ist.strftime("%Y-%m-%d")

        self._login_as(self.teacher)
        self.client.post("/teacher/assessments/create", data={
            "title": "IST Timezone Verified Test",
            "subject_id": str(self.subject.id),
            "academic_year": "2",
            "semester": "3",
            "department": "Test Department",
            "class_section": "Test Section",
            "duration_minutes": "30",
            "total_marks": "20.0",
            "passing_marks": "8.0",
            "exam_date": date_ist_str,
            "start_time": start_ist_time,
            "end_time": end_ist_time,
            "status": "published",
            "integrity_preset": "standard"
        })

        created = CollegeAssessment.find_all({"title": "IST Timezone Verified Test"})
        self.assertTrue(len(created) > 0)
        ist_exam = created[0]

        # In IST, since start_ist_time is 10 minutes ago, live_status must be "Live" (NOT "Upcoming")!
        self.assertEqual(ist_exam.live_status, "Live")

    # --------------------------------------------------------------------------
    # 12. Student Entry Verification Gate
    # --------------------------------------------------------------------------
    def test_student_verification_gate_before_exam(self):
        # Create published live test
        test_exam = CollegeAssessment({
            "title": "Gate Verified Unit Test",
            "slug": "gate-verified-unit-test",
            "subject_id": str(self.subject.id),
            "subject_name": self.subject.name,
            "subject_code": self.subject.code,
            "academic_year": "2",
            "semester": 3,
            "class_section": "Test Section",
            "duration_minutes": 30,
            "total_marks": 10.0,
            "passing_marks": 4.0,
            "status": CollegeAssessment.STATUS_PUBLISHED,
            "result_published": False,
            "start_datetime": datetime.now(timezone.utc) - timedelta(hours=1),
            "end_datetime": datetime.now(timezone.utc) + timedelta(days=2),
            "question_ids": [str(self.q1_mcq.id)]
        }).save()

        self._login_as(self.student)

        # 1. GET /teacher/exam/<slug> without active attempt must render verification gate
        res_gate = self.client.get(f"/teacher/exam/{test_exam.slug}")
        self.assertEqual(res_gate.status_code, 200)
        gate_html = res_gate.get_data(as_text=True)
        self.assertIn("Candidate Identification Details", gate_html)
        self.assertIn("Enrollment / Roll Number", gate_html)

        # 2. POST with student credentials commences the test
        res_start = self.client.post(f"/teacher/exam/{test_exam.slug}", data={
            "student_name": "Rohan Student Verified",
            "enrollment_no": "2026-CSE-VERIFIED-99",
            "student_email": "rohan.student@campus.test",
            "semester": "3"
        })
        self.assertEqual(res_start.status_code, 200)
        exam_html = res_start.get_data(as_text=True)
        self.assertIn("SkillRock Academic Portal", exam_html)

        # 3. Verify attempt was created with the student's entered enrollment
        active_att = CollegeAssessmentAttempt.get_active_attempt(self.student.id, test_exam.id)
        self.assertIsNotNone(active_att)
        self.assertEqual(active_att.user_name, "Rohan Student Verified")
        self.assertEqual(active_att.enrollment, "2026-CSE-VERIFIED-99")
        self.assertEqual(active_att.roll_number, "2026-CSE-VERIFIED-99")

        # 4. GET now directly returns exam room without re-prompting verification
        res_resume = self.client.get(f"/teacher/exam/{test_exam.slug}")
        self.assertEqual(res_resume.status_code, 200)
        self.assertIn("SkillRock Academic Portal", res_resume.get_data(as_text=True))

    # --------------------------------------------------------------------------
    # 13. 7-Day Automatic Retention Cleanup
    # --------------------------------------------------------------------------
    def test_7_day_automatic_retention_cleanup(self):
        # 1. Create an expired assessment (ended 8 days ago)
        expired_test = CollegeAssessment({
            "title": "Expired Test from Last Week",
            "slug": "expired-test-last-week",
            "subject_id": str(self.subject.id),
            "subject_name": self.subject.name,
            "class_section": "Test Section",
            "status": CollegeAssessment.STATUS_PUBLISHED,
            "start_datetime": datetime.now(timezone.utc) - timedelta(days=10),
            "end_datetime": datetime.now(timezone.utc) - timedelta(days=8),
            "created_at": datetime.now(timezone.utc) - timedelta(days=10)
        }).save()

        # Create attempt for this expired test
        expired_att = CollegeAssessmentAttempt({
            "user_id": str(self.student.id),
            "user_name": self.student.name,
            "user_email": self.student.email,
            "assessment_id": str(expired_test.id),
            "status": CollegeAssessmentAttempt.STATUS_SUBMITTED,
            "submitted_at": datetime.now(timezone.utc) - timedelta(days=8)
        }).save()

        # 2. Create a fresh test (ends in 5 days)
        fresh_test = CollegeAssessment({
            "title": "Fresh Active Test",
            "slug": "fresh-active-test",
            "subject_id": str(self.subject.id),
            "subject_name": self.subject.name,
            "class_section": "Test Section",
            "status": CollegeAssessment.STATUS_PUBLISHED,
            "start_datetime": datetime.now(timezone.utc) - timedelta(hours=2),
            "end_datetime": datetime.now(timezone.utc) + timedelta(days=5),
            "created_at": datetime.now(timezone.utc) - timedelta(hours=2)
        }).save()

        # Run 7-day retention cleanup
        deleted_count = CollegeAssessment.cleanup_expired_assessments(retention_days=7)
        self.assertGreaterEqual(deleted_count, 1)

        # Verify expired test & attempt are deleted
        self.assertIsNone(CollegeAssessment.get_by_id(expired_test.id))
        self.assertIsNone(CollegeAssessmentAttempt.get_by_id(expired_att.id))

        # Verify fresh test is still present and safe
        self.assertIsNotNone(CollegeAssessment.get_by_id(fresh_test.id))

if __name__ == "__main__":
    unittest.main()
