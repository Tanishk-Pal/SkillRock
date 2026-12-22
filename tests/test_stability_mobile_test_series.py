import os
import unittest

os.environ["TESTING"] = "1"
os.environ["MONGODB_URI"] = ""

from app import create_app
from models.mongo import User, Course, Enrollment, get_db
from models.academic_assessment import (
    AcademicSubject,
    AcademicQuestion,
    CollegeAssessment,
    CollegeAssessmentAttempt,
)


class StabilityMobileTestSeriesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True
        cls.client = cls.app.test_client()

    def setUp(self):
        User._user_cache.clear()
        Course.invalidate_published_cache()
        db = get_db()
        for col in db.list_collection_names():
            db[col].delete_many({})

        self.student = User({
            "name": "Aarav Student",
            "email": "aarav.stable@skillrock.test",
            "role": "student",
            "is_verified": True,
            "hod_approval_status": "approved",
        })
        self.student.set_password("TestPass123!")
        self.student.save()

        self.teacher = User({
            "name": "Prof Sharma",
            "email": "sharma.faculty@skillrock.test",
            "role": "teacher",
            "is_teacher": True,
            "is_verified": True,
        })
        self.teacher.set_password("TeacherPass123!")
        self.teacher.save()

    def _login(self, email, password):
        res = self.client.post("/login", data={"email": email, "password": password}, follow_redirects=True)
        self.assertEqual(res.status_code, 200)

    def test_r1_locked_paid_course_and_start_seconds_progress(self):
        # Paid course should not render YouTube player script that would wipe Buy Now / Intro preview
        paid = Course({
            "title": "Paid System Design",
            "slug": "paid-system-design",
            "youtube_url": "https://www.youtube.com/watch?v=kqtD5dpn9C8",
            "intro_youtube_url": "https://www.youtube.com/watch?v=rfscVS0vtbw",
            "is_paid": True,
            "price": 499,
            "is_published": True,
        }).save()

        self._login("aarav.stable@skillrock.test", "TestPass123!")
        resp = self.client.get(f"/learning/courses/{paid.slug}")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn("skillrock-restricted-player-preview", html)
        self.assertNotIn("new YT.Player('skillrockYtPlayer'", html)

        # Free multi-lesson with start_seconds=600 should not clamp first progress ping to 30s
        free = Course({
            "title": "Segmented Python",
            "slug": "segmented-python",
            "is_published": True,
            "lessons": [
                {"id": "seg1", "topic": "Core", "title": "Part 1", "youtube_url": "https://youtu.be/kqtD5dpn9C8", "start_seconds": 600, "order": 1},
                {"id": "seg2", "topic": "Core", "title": "Part 2", "youtube_url": "https://youtu.be/rfscVS0vtbw", "start_seconds": 0, "order": 2},
            ],
        }).save()
        Enrollment({"user_id": str(self.student.id), "course_id": str(free.id), "status": "enrolled"}).save()

        p_res = self.client.post("/learning/progress/save", json={
            "course_id": str(free.id),
            "lesson_id": "seg1",
            "watch_seconds": 612,
            "video_duration": 1200,
        })
        self.assertEqual(p_res.status_code, 200)
        data = p_res.get_json()
        self.assertTrue(data["success"])
        self.assertGreaterEqual(data["lesson_progress"]["seg1"]["max_watch_seconds"], 612)

        detail_html = self.client.get(f"/learning/courses/{free.slug}").get_data(as_text=True)
        self.assertIn("skillrockErrorFallback", detail_html)
        self.assertIn("player.destroy()", detail_html)
        self.assertIn("desktopCurriculumAnchor", detail_html)
        self.assertIn("mobileCurriculumAnchor", detail_html)
        self.assertNotIn("Chapter Playlist (Click to Jump Video)", detail_html)

    def test_r2_shell_bloat_removed_and_mobile_css_present(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        html = res.get_data(as_text=True)
        self.assertIn("viewport-fit=cover", html)
        self.assertIn("visitorMobileMenuBtn", html)
        self.assertNotIn('id="youtubeSkeleton"', html)

        login_html = self.client.get("/login").get_data(as_text=True)
        self.assertEqual(login_html.count("<!-- Embedded Styles to Guarantee Perfect Presentation"), 0)

    def test_r3_mobile_teacher_exam_submit_json_true_false_and_result_labels(self):
        subj = AcademicSubject({
            "name": "Data Structures",
            "code": "CS201",
            "year": 2,
            "semester": 3,
            "is_active": True,
        }).save()

        q1 = AcademicQuestion({
            "subject_id": str(subj.id),
            "teacher_id": str(self.teacher.id),
            "question_type": AcademicQuestion.TYPE_MCQ,
            "question_text": "What is binary search complexity?",
            "options": [
                {"id": "opt_1", "text": "O(n)"},
                {"id": "opt_2", "text": "O(log n)"},
            ],
            "correct_answers": ["opt_2"],
            "marks": 2.0,
        }).save()

        q2 = AcademicQuestion({
            "subject_id": str(subj.id),
            "teacher_id": str(self.teacher.id),
            "question_type": AcademicQuestion.TYPE_TRUE_FALSE,
            "question_text": "Stacks follow LIFO.",
            "options": [
                {"id": "opt_true", "text": "True"},
                {"id": "opt_false", "text": "False"},
            ],
            "correct_answers": ["opt_true"],
            "marks": 2.0,
        }).save()

        q3 = AcademicQuestion({
            "subject_id": str(subj.id),
            "teacher_id": str(self.teacher.id),
            "question_type": AcademicQuestion.TYPE_PARAGRAPH,
            "question_text": "Explain stack overflow.",
            "grading_keywords": ["memory", "stack"],
            "marks": 2.0,
        }).save()

        assessment = CollegeAssessment({
            "title": "Unit Test Mobile Submit",
            "slug": "unit-test-mobile-submit",
            "subject_id": str(subj.id),
            "subject_name": subj.name,
            "subject_code": subj.code,
            "academic_year": 2,
            "semester": 3,
            "teacher_id": str(self.teacher.id),
            "teacher_name": self.teacher.name,
            "question_ids": [str(q1.id), str(q2.id), str(q3.id)],
            "total_marks": 6.0,
            "passing_marks": 2.0,
            "duration_minutes": 30,
            "status": CollegeAssessment.STATUS_PUBLISHED,
            "result_published": True,
        }).save()

        self._login("aarav.stable@skillrock.test", "TestPass123!")

        landing_html = self.client.get("/test-series?year=2").get_data(as_text=True)
        self.assertIn("ts-cards-grid", landing_html)
        self.assertIn("Unit Test Mobile Submit", landing_html)

        exam_resp = self.client.post(f"/teacher/exam/{assessment.slug}", data={
            "student_name": "Aarav Student",
            "enrollment_no": "CS2026-01",
            "student_email": "aarav.stable@skillrock.test",
            "semester": "3",
        })
        self.assertEqual(exam_resp.status_code, 200)
        exam_html = exam_resp.get_data(as_text=True)
        self.assertIn("paletteSubmitBtn", exam_html)
        self.assertIn("submitFinalExam", exam_html)
        self.assertIn("Finish &amp; Submit", exam_html)
        self.assertIn("escapeHtml", exam_html)

        attempt = CollegeAssessmentAttempt.find_all({
            "user_id": str(self.student.id),
            "assessment_id": str(assessment.id),
        }, limit=1)[0]

        sub_resp = self.client.post(
            f"/teacher/exam/{attempt.id}/submit",
            json={
                "responses": {
                    str(q1.id): {"answer": "opt_2", "marked_for_review": False},
                    str(q2.id): {"answer": "opt_true", "marked_for_review": False},
                    str(q3.id): {"answer": "Occurs when stack memory limit is exceeded.", "marked_for_review": False},
                }
            },
            headers={"Accept": "application/json"},
        )
        self.assertEqual(sub_resp.status_code, 200)
        sub_data = sub_resp.get_json()
        self.assertTrue(sub_data["success"])
        self.assertIn(f"/teacher/exam/result/{attempt.id}", sub_data["redirect_url"])
        self.assertEqual(sub_data["score"], 6.0)

        # Cancelled attempt must be rejected
        cancelled = CollegeAssessmentAttempt({
            "assessment_id": str(assessment.id),
            "user_id": str(self.student.id),
            "roll_number": "CS2026-02",
            "status": CollegeAssessmentAttempt.STATUS_CANCELLED,
        }).save()
        c_resp = self.client.post(
            f"/teacher/exam/{cancelled.id}/submit",
            json={"responses": {}},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(c_resp.status_code, 400)

        # Result page shows option text ("O(log n)", "True") instead of raw opt IDs
        res_html = self.client.get(f"/teacher/exam/result/{attempt.id}").get_data(as_text=True)
        self.assertIn("O(log n)", res_html)
        self.assertNotIn("opt_2", res_html)

    def test_r4_all_courses_assignment_and_certificate_open_cleanly(self):
        self._login("aarav.stable@skillrock.test", "TestPass123!")
        from models import ensure_default_courses
        from models.mongo import Certificate
        ensure_default_courses()
        Course._published_courses_cache = None
        courses = Course.get_published_courses()
        self.assertTrue(len(courses) >= 10)
        for c in courses:
            asg = c.assignment
            self.assertIsNotNone(asg, f"Missing assignment for {c.slug}")
            enr = Enrollment.get_by_user_course(self.student.id, c.id)
            if not enr:
                enr = Enrollment({
                    "user_id": str(self.student.id),
                    "course_id": str(c.id),
                    "status": "in_progress",
                })
            enr.watch_percent = 90
            enr.video_completed = True
            enr.save()

            page = self.client.get(f"/learning/courses/{c.slug}").get_data(as_text=True)
            self.assertNotIn('href="#project-assignment"', page)
            self.assertIn(f"/learning/submit/{asg.id}", page)
            self.assertIn("Open &amp; Submit Assignment to Unlock Certificate", page)

            asg_detail = self.client.get(f"/learning/assignment/{asg.id}")
            self.assertEqual(asg_detail.status_code, 200, f"assignment_detail failed for {c.slug}")

            sub_page = self.client.get(f"/learning/submit/{asg.id}")
            self.assertEqual(sub_page.status_code, 200, f"submit_project failed for {c.slug}")

        # Verify certificate opens cleanly for a completed course
        sample_c = courses[0]
        cert = Certificate({
            "user_id": str(self.student.id),
            "course_id": str(sample_c.id),
            "certificate_id": "SR-TEST-9999",
            "student_name": self.student.name,
            "course_title": sample_c.title,
        }).save()
        cert_resp = self.client.get(f"/learning/certificate/{cert.certificate_id}")
        self.assertEqual(cert_resp.status_code, 200)
        c_html = self.client.get(f"/learning/courses/{sample_c.slug}").get_data(as_text=True)
        self.assertIn(f"/learning/certificate/{cert.certificate_id}", c_html)


if __name__ == "__main__":
    unittest.main()
