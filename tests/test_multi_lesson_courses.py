import json
import os
import sys
import unittest

os.environ["MONGODB_URI"] = ""
os.environ["TESTING"] = "1"

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import models.mongo as mongo_mod
mongo_mod._db = None
mongo_mod._mongo_client = None

from app import create_app
from models.mongo import get_db, User, Course, Enrollment


class TestMultiLessonCourses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        mongo_mod._db = None
        mongo_mod._mongo_client = None
        cls.app = create_app()
        cls.app.config["TESTING"] = True
        cls.app.config["WTF_CSRF_ENABLED"] = False
        cls.client = cls.app.test_client()

    def setUp(self):
        User._user_cache.clear()
        Course.invalidate_published_cache()
        self.db = get_db()
        self.db.users.delete_many({"email": {"$regex": r"@multi-les\.test$"}})
        self.db.courses.delete_many({"slug": {"$regex": r"^multi-les-"}})

    def tearDown(self):
        self.db.users.delete_many({"email": {"$regex": r"@multi-les\.test$"}})
        self.db.courses.delete_many({"slug": {"$regex": r"^multi-les-"}})
        Course.invalidate_published_cache()

    def _make_user(self, prefix, role="student"):
        u = User({
            "email": f"{prefix}@multi-les.test",
            "name": prefix.title(),
            "role": role,
        })
        u.set_password("TestPass123!")
        u.save()
        return u

    def _login(self, user):
        with self.client.session_transaction() as sess:
            sess["_user_id"] = str(user.id)
            sess["_fresh"] = True

    def test_01_admin_creates_paid_course_with_intro_and_topic_lessons(self):
        admin = self._make_user("adm_multi", role="admin")
        self._login(admin)

        lessons_payload = [
            {
                "id": "les_vars",
                "topic": "Core Basics",
                "title": "Variables & Types",
                "youtube_url": "https://www.youtube.com/watch?v=rfscVS0vtbw",
                "duration": "15:20",
                "start_seconds": 60,
            },
            {
                "id": "les_numpy",
                "topic": "Libraries",
                "title": "NumPy & Selenium Automation",
                "youtube_url": "https://youtu.be/QUT1VHiLmmI",
                "duration": "24:10",
                "start_seconds": 0,
            },
        ]

        res = self.client.post("/admin/courses/new", data={
            "title": "multi-les Python Pro",
            "category": "Programming",
            "difficulty": "Beginner",
            "estimated_duration": "12 Hours",
            "instructor": "SkillRock Faculty",
            "youtube_url": "",
            "intro_youtube_url": "https://www.youtube.com/watch?v=kqtD5dpn9C8",
            "lessons_json": json.dumps(lessons_payload),
            "description": "Complete multi-video Python course covering topics and libraries.",
            "pricing_type": "paid",
            "price": "499",
            "is_published": "on",
            "assignment_title": "Python Capstone",
            "evaluation_type": "project_based",
        }, follow_redirects=False)
        self.assertEqual(res.status_code, 302)

        course = Course.get_by_slug("multi-les-python-pro")
        self.assertIsNotNone(course)
        self.assertEqual(course.intro_youtube_id, "kqtD5dpn9C8")
        self.assertEqual(len(course.lessons), 2)
        self.assertEqual(course.lessons[0]["youtube_video_id"], "rfscVS0vtbw")
        self.assertEqual(course.lessons[1]["topic"], "Libraries")

        # Unpaid student sees Free Intro Preview & Topic Curriculum Preview, but cannot stream/save paid progress
        student = self._make_user("stu_unpaid", role="student")
        self._login(student)

        page_res = self.client.get(f"/learning/courses/{course.slug}")
        self.assertEqual(page_res.status_code, 200)
        html = page_res.get_data(as_text=True)
        self.assertIn("Watch Free Intro Video", html)
        self.assertIn("Variables &amp; Types", html)
        self.assertIn("NumPy &amp; Selenium Automation", html)
        self.assertIn("https://www.youtube.com/embed/kqtD5dpn9C8", html)

        prog_res = self.client.post("/learning/progress/save", json={
            "course_id": str(course.id),
            "lesson_id": "les_vars",
            "watch_seconds": 30,
            "video_duration": 100,
        })
        self.assertEqual(prog_res.status_code, 403)

    def test_02_multi_lesson_progress_aggregation_and_legacy_fallback(self):
        # Free 2-lesson course
        course = Course({
            "title": "multi-les Web Free",
            "slug": "multi-les-web-free",
            "category": "Web Development",
            "youtube_url": "https://www.youtube.com/watch?v=rfscVS0vtbw",
            "lessons": [
                {"id": "l1", "topic": "HTML", "title": "Semantic Tags", "youtube_url": "https://www.youtube.com/watch?v=rfscVS0vtbw", "duration": "10:00"},
                {"id": "l2", "topic": "CSS", "title": "Flexbox & Grid", "youtube_url": "https://youtu.be/QUT1VHiLmmI", "duration": "12:00"},
            ],
            "is_paid": False,
            "is_published": True,
        }).save()

        student = self._make_user("stu_free", role="student")
        self._login(student)

        # Watch 20s out of 20s on Lesson 1 -> 50% overall across 2 lessons
        r1 = self.client.post("/learning/progress/save", json={
            "course_id": str(course.id),
            "lesson_id": "l1",
            "watch_seconds": 20,
            "video_duration": 20,
        })
        self.assertEqual(r1.status_code, 200)
        d1 = r1.get_json()
        self.assertTrue(d1["success"])
        self.assertEqual(d1["watch_percent"], 50)
        self.assertTrue(d1["lesson_progress"]["l1"]["completed"])
        self.assertFalse(d1["video_completed"])

        # Watch 20s out of 20s on Lesson 2 -> 100% overall -> video_completed=True
        r2 = self.client.post("/learning/progress/save", json={
            "course_id": str(course.id),
            "lesson_id": "l2",
            "watch_seconds": 20,
            "video_duration": 20,
        })
        self.assertEqual(r2.status_code, 200)
        d2 = r2.get_json()
        self.assertEqual(d2["watch_percent"], 100)
        self.assertTrue(d2["video_completed"])

        # Verify course detail renders playlist Autoplay Next toggle & Up Next overlay hooks
        detail = self.client.get("/learning/courses/multi-les-web-free")
        self.assertEqual(detail.status_code, 200)
        detail_html = detail.get_data(as_text=True)
        self.assertIn("autoplayNextToggle", detail_html)
        self.assertIn("btnOverlayNextLecture", detail_html)
        self.assertIn("playNextLessonById", detail_html)

        # Verify my-learning batched route renders smoothly
        ml = self.client.get("/learning/my-learning")
        self.assertEqual(ml.status_code, 200)
        self.assertIn("multi-les Web Free", ml.get_data(as_text=True))

        # Legacy single-video course without `lessons` still yields 1 effective lesson
        legacy = Course({
            "title": "multi-les Legacy",
            "slug": "multi-les-legacy",
            "youtube_url": "https://www.youtube.com/watch?v=rfscVS0vtbw",
            "is_published": True,
        })
        self.assertEqual(len(legacy.effective_lessons), 1)
        self.assertEqual(legacy.effective_lessons[0]["id"], "main")


if __name__ == "__main__":
    unittest.main()
