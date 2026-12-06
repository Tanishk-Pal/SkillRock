import os
import sys
import unittest
import urllib.error
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from unittest.mock import patch

# Strictly isolate tests to mongomock so live production MongoDB is never touched
os.environ["MONGODB_URI"] = ""
os.environ["TESTING"] = "1"

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import models.mongo as mongo_mod
mongo_mod._db = None
mongo_mod._mongo_client = None

from bson import ObjectId
from app import create_app
from config import Config
from models.mongo import get_db, init_indexes, extract_youtube_id, User, Connection, Message
from models.challenge import (
    MonthlyChallenge,
    ChallengeEnrollment,
    AssessmentQuestion,
    AssessmentAttempt,
    ChallengeAssignmentSubmission,
    RefundClaim,
)
from models.default_challenge_data import ensure_default_monthly_challenge
from models.test_series import UserEntitlement, TestDefinition
from services.matching import get_top_matches_for_user, _top_matches_cache
from routes.chat import _get_user_conversations
from routes.bhavishya import call_bhavishya_gemini


class TestDbSafetyAndPerf(unittest.TestCase):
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
        _top_matches_cache.clear()
        self.db = get_db()
        for coll in (
            "users",
            "connections",
            "messages",
            "notifications",
            "swap_requests",
            "payments",
            "monthly_challenges",
            "challenge_enrollments",
            "challenge_assessment_questions",
            "challenge_assessment_attempts",
            "challenge_submissions",
            "refund_claims",
            "user_entitlements",
            "user_access",
        ):
            self.db[coll].delete_many({})

    def tearDown(self):
        User._user_cache.clear()
        _top_matches_cache.clear()

    def _make_user(self, prefix, name="Student", role="student", college="IIT Delhi", branch="CSE", year="3rd",
                   teach=None, learn=None, created_at=None):
        u = User({
            "email": f"{prefix}@m1perf.test",
            "name": name,
            "role": role,
            "is_admin": role == "admin",
            "college": college,
            "branch": branch,
            "year": year,
            "teaching_skills": [{"name": s, "level": "Intermediate"} for s in (teach or [])],
            "learning_skills": [{"name": s, "level": "Beginner"} for s in (learn or [])],
            "created_at": created_at or datetime.now(timezone.utc),
        })
        u.set_password("TestPass123!")
        u.save()
        return u

    def _login(self, user):
        with self.client.session_transaction() as sess:
            sess["_user_id"] = str(user.id)
            sess["_fresh"] = True

    # 1. TESTING=1 DB Isolation
    def test_testing_env_isolation_subprocess_and_reset(self):
        import importlib
        import subprocess
        import config as cfg_mod

        # Even if MONGODB_URI is forced in env while TESTING is truthy, config & get_db must isolate to mongomock
        for tval in ("1", "true", "True", "yes"):
            env = dict(os.environ)
            env["TESTING"] = tval
            env["MONGODB_URI"] = "mongodb://prod-should-never-connect:27017/prod"
            code = (
                "import models.mongo as m; from config import Config; "
                "assert Config.TESTING is True; "
                "assert Config.MONGODB_URI == ''; "
                "db = m.get_db(); "
                "assert type(m._mongo_client).__module__.startswith('mongomock')"
            )
            res = subprocess.run(
                [sys.executable, "-c", code],
                cwd=os.path.abspath(os.path.join(os.path.dirname(__file__), "..")),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(res.returncode, 0, f"TESTING={tval!r} failed: {res.stderr}")

        # In-process reset: if cached client wasn't mongomock while testing is active, get_db() resets to mongomock
        orig_client = mongo_mod._mongo_client
        orig_db = mongo_mod._db
        try:
            mongo_mod._mongo_client = SimpleNamespace()  # non-mongomock fake
            mongo_mod._db = SimpleNamespace()
            db = get_db()
            self.assertIsNotNone(db)
            self.assertTrue(type(mongo_mod._mongo_client).__module__.startswith("mongomock"))
        finally:
            mongo_mod._mongo_client = orig_client
            mongo_mod._db = orig_db
            importlib.reload(cfg_mod)

    # 2. init_indexes()
    def test_init_indexes_creates_required_indexes(self):
        init_indexes(self.db)
        expected = {
            "notifications": [
                [("recipient_id", 1), ("is_read", 1), ("created_at", -1)],
                [("recipient_id", 1), ("created_at", -1)],
            ],
            "users": [
                [("created_at", -1)],
            ],
            "messages": [
                [("receiver_id", 1), ("sender_id", 1), ("created_at", -1)],
                [("created_at", -1)],
            ],
            "submissions": [
                [("user_id", 1), ("course_id", 1), ("step_number", 1)],
                [("user_id", 1), ("created_at", -1)],
            ],
            "assignments": [
                [("course_id", 1), ("step_number", 1)],
            ],
        }
        for coll_name, required_keys_list in expected.items():
            idx_info = self.db[coll_name].index_information()
            existing_keys = [v["key"] for v in idx_info.values()]
            for req_key in required_keys_list:
                self.assertIn(req_key, existing_keys, f"Missing index {req_key} on {coll_name}: {existing_keys}")

    # 3. extract_youtube_id()
    def test_extract_youtube_id_matrix(self):
        cases = [
            ("https://www.youtube.com/watch?v=xk4_1vDrzzo", "xk4_1vDrzzo"),
            ("https://www.youtube.com/watch?v=xk4_1vDrzzo&list=PL12345", "xk4_1vDrzzo"),
            ("https://www.youtube.com/watch?list=PL12345&v=xk4_1vDrzzo", "xk4_1vDrzzo"),
            ("https://youtu.be/xk4_1vDrzzo?list=PL12345", "xk4_1vDrzzo"),
            ("https://youtu.be/xk4_1vDrzzo/", "xk4_1vDrzzo"),
            ("https://www.youtube.com/shorts/xk4_1vDrzzo", "xk4_1vDrzzo"),
            ("https://www.youtube.com/live/xk4_1vDrzzo?feature=share", "xk4_1vDrzzo"),
            ("https://www.youtube.com/embed/xk4_1vDrzzo#t=10", "xk4_1vDrzzo"),
            ("https://www.youtube.com/embed/videoseries?list=PL12345", "playlist:PL12345"),
            ("https://www.youtube.com/playlist?list=PL12345", "playlist:PL12345"),
            ("xk4_1vDrzzo", "xk4_1vDrzzo"),
            ("videoseries", ""),
            ("", ""),
            (None, ""),
            ("https://example.com", ""),
            ("https://www.youtube.com/watch?v=toolong123456", ""),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(extract_youtube_id(raw), expected)

    # 4. app.py gzip & inject_global_data
    def test_gzip_and_inject_global_data_guards(self):
        # Static asset is NOT gzipped
        resp_static = self.client.get("/static/css/style.css", headers={"Accept-Encoding": "gzip, deflate"})
        try:
            if resp_static.status_code == 200:
                self.assertNotIn("gzip", resp_static.headers.get("Content-Encoding", ""))
        finally:
            resp_static.close()

        # Dynamic HTML > 500 bytes IS gzipped with weak ETag + Vary
        resp_html = self.client.get("/login", headers={"Accept-Encoding": "gzip, deflate"})
        self.assertEqual(resp_html.status_code, 200)
        self.assertEqual(resp_html.headers.get("Content-Encoding"), "gzip")
        self.assertIn("Accept-Encoding", resp_html.headers.get("Vary", ""))
        etag = resp_html.headers.get("ETag")
        if etag:
            self.assertTrue(etag.startswith("W/"))

        # inject_global_data skips payments.count_documents for non-admin users & non-/admin pages for admins
        student = self._make_user("stud_global", role="student")
        admin = self._make_user("adm_global", role="admin")
        self.db.payments.insert_one({"status": "pending", "user_id": str(student.id)})

        payments_coll = self.db.payments
        orig_count = payments_coll.count_documents
        calls = []

        def spy_count(*args, **kwargs):
            calls.append(args)
            return orig_count(*args, **kwargs)

        with patch.object(payments_coll, "count_documents", side_effect=spy_count):
            self._login(student)
            r1 = self.client.get("/discover")
            self.assertEqual(r1.status_code, 200)
            self.assertEqual(len(calls), 0)

            self._login(admin)
            r2 = self.client.get("/discover")
            self.assertEqual(r2.status_code, 200)
            self.assertEqual(len(calls), 0)

            r3 = self.client.get("/admin/dashboard")
            self.assertEqual(r3.status_code, 200)
            self.assertGreaterEqual(len(calls), 1)

    # 5. Bounded/projected discover, matching & User.get_by_ids cache safety
    def test_discover_matching_bounded_projected_and_cache_safety(self):
        me = self._make_user("me_disc", name="Aryan", college="IIT Delhi", branch="CSE",
                             teach=["Python"], learn=["React"])
        p1 = self._make_user("p1_disc", name="Priya", college="NIT Trichy", branch="ECE",
                             teach=["React"], learn=["Python"])
        p2 = self._make_user("p2_disc", name="Kabir", college="BITS Pilani", branch="ME",
                             teach=["Figma"], learn=["Java"])

        # User.get_by_ids with projection must NOT pollute User._user_cache
        User._user_cache.clear()
        batched = User.get_by_ids([p1.id, str(p2.id), "nonexistent"], projection={"name": 1})
        self.assertIn(str(p1.id), batched)
        self.assertIn(str(p2.id), batched)
        self.assertEqual(len(User._user_cache), 0)

        self._login(me)
        resp = self.client.get("/discover?q=Priya&college=NIT+Trichy&branch=ECE")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn("Priya", html)
        self.assertNotIn("Kabir", html)
        # Dropdowns still contain BITS Pilani from distinct()
        self.assertIn("BITS Pilani", html)

        # Matching respects candidate bound and projection
        captured_calls = []
        orig_find_all = User.find_all

        def spy_find_all(*args, **kwargs):
            captured_calls.append((args, kwargs))
            return orig_find_all(*args, **kwargs)

        with patch.object(User, "find_all", side_effect=spy_find_all):
            matches = get_top_matches_for_user(me, limit=2)
        self.assertEqual(len(matches), 2)
        self.assertEqual(str(matches[0]["user"].id), str(p1.id))
        self.assertEqual(len(captured_calls), 1)
        self.assertIsNotNone(captured_calls[0][1].get("limit"))
        self.assertIsNotNone(captured_calls[0][1].get("projection"))

    # 6. Batched _get_user_conversations query count & sorting
    def test_chat_conversations_batched_constant_queries(self):
        me = self._make_user("chat_me", name="Me")
        now = datetime.now(timezone.utc)
        partners = []
        for i in range(10):
            p = self._make_user(f"chat_p{i}", name=f"Partner {i}")
            partners.append(p)
            conn = Connection({
                "user1_id": str(me.id),
                "user2_id": str(p.id),
                "created_at": now - timedelta(days=20 - i),
            })
            conn.save()
            # Unread messages from partner i (i % 3 + 1 messages)
            for j in range((i % 3) + 1):
                msg_dt = (now - timedelta(minutes=100 - i * 5 - j)).replace(tzinfo=None) if i % 2 == 0 else (now - timedelta(minutes=100 - i * 5 - j))
                self.db.messages.insert_one({
                    "sender_id": str(p.id),
                    "receiver_id": str(me.id),
                    "text": f"Msg {i}-{j}",
                    "is_read": False,
                    "created_at": msg_dt,
                })

        agg_calls = []
        orig_agg = self.db.messages.aggregate

        def spy_agg(*args, **kwargs):
            agg_calls.append(args)
            return orig_agg(*args, **kwargs)

        with patch.object(User, "get_by_id", side_effect=AssertionError("Should not call User.get_by_id in loop")), \
             patch.object(self.db.messages, "aggregate", side_effect=spy_agg):
            convs = _get_user_conversations(me.id)

        self.assertEqual(len(convs), 10)
        self.assertEqual(len(agg_calls), 2)
        # Partner 9 had the latest message
        self.assertEqual(str(convs[0]["partner"].id), str(partners[9].id))
        self.assertEqual(convs[0]["unread_count"], (9 % 3) + 1)
        self.assertEqual(convs[0]["last_message"].text, f"Msg 9-{(9 % 3)}")

    # 7. Challenge seeding guard + mongomock reset + is_published=False preservation
    def test_challenge_seeding_guard_and_reset_recovery(self):
        ensure_default_monthly_challenge()
        # Steady-state GET /challenge must NOT call ensure_default_monthly_challenge
        with patch("routes.challenge.ensure_default_monthly_challenge", side_effect=AssertionError("Should not re-seed")):
            r1 = self.client.get("/challenge")
            self.assertEqual(r1.status_code, 200)

        # Admin unpublishes the only challenge -> GET /challenge must NOT resurrect it
        self.db.monthly_challenges.update_many({}, {"$set": {"is_published": False, "is_active": False}})
        with patch("routes.challenge.ensure_default_monthly_challenge", side_effect=AssertionError("Should not overwrite unpublished")):
            r2 = self.client.get("/challenge")
            self.assertEqual(r2.status_code, 200)
        doc = self.db.monthly_challenges.find_one({})
        self.assertFalse(doc["is_published"])

        # Empty collection auto-re-seeds on GET /challenge
        self.db.monthly_challenges.delete_many({})
        r3 = self.client.get("/challenge")
        self.assertEqual(r3.status_code, 200)
        self.assertEqual(self.db.monthly_challenges.count_documents({}), 1)

        # Simulated mongomock reset in tests also auto-re-seeds on GET /challenge
        mongo_mod._db = None
        mongo_mod._mongo_client = None
        r4 = self.client.get("/challenge")
        self.assertEqual(r4.status_code, 200)
        self.db = get_db()
        self.assertEqual(self.db.monthly_challenges.count_documents({}), 1)

    # 8. AssessmentQuestion.get_by_ids 50-Q submit
    def test_assessment_question_batch_50q_submit(self):
        ensure_default_monthly_challenge()
        ch = MonthlyChallenge.get_all_active()[0]
        student = self._make_user("assess_stud", name="Quiz User")
        enr = ChallengeEnrollment({
            "user_id": str(student.id),
            "challenge_id": ch.challenge_id,
            "challenge_slug": ch.slug,
        })
        enr.save()

        qs = AssessmentQuestion.get_by_challenge(ch.slug)[:50]
        self.assertGreaterEqual(len(qs), 50)
        q_ids = [str(q.id) for q in qs]
        answers = {str(q.id): q.correct_option for q in qs}

        att = AssessmentAttempt({
            "user_id": str(student.id),
            "challenge_id": ch.challenge_id,
            "challenge_slug": ch.slug,
            "question_ids": q_ids,
        })
        att.save()

        # Verify get_by_ids handles mixed ID types & missing IDs
        mixed_map = AssessmentQuestion.get_by_ids([q_ids[0], qs[1].question_id, q_ids[0], "nonexistent-qid"])
        self.assertIn(q_ids[0], mixed_map)
        self.assertIn(qs[1].question_id, mixed_map)

        q_coll = self.db.challenge_assessment_questions
        orig_find = q_coll.find
        find_calls = []

        def spy_find(*args, **kwargs):
            find_calls.append(args)
            return orig_find(*args, **kwargs)

        self._login(student)
        with patch.object(AssessmentQuestion, "get_by_id", side_effect=AssertionError("Should batch via get_by_ids")), \
             patch.object(q_coll, "find", side_effect=spy_find):
            resp = self.client.post(
                f"/challenge/{ch.slug}/assessment/submit",
                json={"attempt_id": str(att.id), "answers": answers},
            )
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["score"], 50)
        self.assertEqual(len(find_calls), 1)

    # 9. MonthlyChallenge.enrolled_count batching (no double count)
    def test_monthly_challenge_enrolled_count_batched_no_double_count(self):
        ch1 = MonthlyChallenge({
            "challenge_id": "same-id-slug",
            "slug": "same-id-slug",
            "title": "Challenge One",
            "is_published": True,
        }).save()
        ch2 = MonthlyChallenge({
            "challenge_id": "mc-two-id",
            "slug": "challenge-two-slug",
            "title": "Challenge Two",
            "is_published": True,
        }).save()

        # 2 enrollments on ch1 (where challenge_id == challenge_slug), 1 on ch2 (matched by slug)
        self.db.challenge_enrollments.insert_many([
            {"user_id": "u1", "challenge_id": "same-id-slug", "challenge_slug": "same-id-slug"},
            {"user_id": "u2", "challenge_id": "same-id-slug", "challenge_slug": "same-id-slug"},
            {"user_id": "u3", "challenge_id": "mc-two-id", "challenge_slug": "challenge-two-slug"},
        ])

        challenges = MonthlyChallenge.get_all_active()
        by_slug = {c.slug: c for c in challenges}

        with patch.object(self.db.challenge_enrollments, "count_documents", side_effect=AssertionError("Should use cached batch count")):
            self.assertEqual(by_slug["same-id-slug"].enrolled_count, 2)
            self.assertEqual(by_slug["same-id-slug"].to_dict()["enrolled_count"], 2)
            self.assertEqual(by_slug["challenge-two-slug"].enrolled_count, 1)

    # 10. Admin batched user lookups
    def test_admin_routes_batch_user_lookups(self):
        admin = self._make_user("adm_batch", name="Admin", role="admin")
        u1 = self._make_user("u1_batch", name="Alice")
        u2 = self._make_user("u2_batch", name="Bob")
        missing_id = str(ObjectId())

        self.db.connections.insert_many([
            {"user1_id": str(u1.id), "user2_id": str(u2.id), "created_at": datetime.now(timezone.utc)},
            {"user1_id": str(u1.id), "user2_id": missing_id, "created_at": datetime.now(timezone.utc)},
        ])
        self.db.messages.insert_many([
            {"sender_id": str(u1.id), "receiver_id": str(u2.id), "content": "hi", "created_at": datetime.now(timezone.utc)},
            {"sender_id": str(u1.id), "receiver_id": missing_id, "content": "yo", "created_at": datetime.now(timezone.utc)},
        ])
        ChallengeAssignmentSubmission({
            "user_id": str(u1.id),
            "challenge_slug": "python-28-day-challenge",
            "repo_url": "https://github.com/test/repo",
        }).save()
        RefundClaim({
            "user_id": str(u2.id),
            "enrollment_id": "enr-1",
            "challenge_slug": "python-28-day-challenge",
            "account_holder_name": "Bob",
        }).save()

        self._login(admin)
        with patch.object(User, "get_by_id", side_effect=lambda uid: admin if str(uid) == str(admin.id) else (_ for _ in ()).throw(AssertionError(f"Unbatched User.get_by_id({uid})"))):
            for path in (
                "/admin/dashboard",
                "/admin/connections",
                "/admin/messages",
                "/admin/challenges",
                "/admin/challenges/submissions",
                "/admin/challenges/refunds",
            ):
                resp = self.client.get(path)
                self.assertEqual(resp.status_code, 200, f"{path} failed with {resp.status_code}")

        # Also test /admin/users/<id> (only u1 + admin allowed via get_by_id)
        with patch.object(User, "get_by_id", side_effect=lambda uid: admin if str(uid) == str(admin.id) else (u1 if str(uid) == str(u1.id) else (_ for _ in ()).throw(AssertionError(f"Unbatched peer lookup {uid}")))):
            resp_detail = self.client.get(f"/admin/users/{u1.id}")
            self.assertEqual(resp_detail.status_code, 200)

    # 11. UserEntitlement.has_access_to_test batching
    def test_user_entitlement_has_access_to_test_batched(self):
        student = self._make_user("ent_stud")
        paid_test = TestDefinition({
            "_id": ObjectId(),
            "title": "Paid Test",
            "is_free": False,
            "is_paid": True,
            "price": 199.0,
            "pack_ids": ["pack-1", "pack-2", "pack-3"],
        })
        UserEntitlement({
            "user_id": str(student.id),
            "pack_id": "pack-3",
            "pack_slug": "pack-3-slug",
            "is_active": True,
        }).save()

        ent_coll = self.db.user_entitlements
        orig_find_one = ent_coll.find_one
        calls = []

        def spy_find_one(*args, **kwargs):
            calls.append(args)
            return orig_find_one(*args, **kwargs)

        with patch.object(ent_coll, "find_one", side_effect=spy_find_one):
            self.assertTrue(UserEntitlement.has_access_to_test(student, paid_test))
        self.assertEqual(len(calls), 1)

        # pack_slug match & inactive entitlement & empty pack_ids
        by_slug_test = TestDefinition({
            "_id": ObjectId(),
            "is_free": False,
            "is_paid": True,
            "price": 199.0,
            "pack_ids": ["pack-3-slug"],
        })
        self.assertTrue(UserEntitlement.has_access_to_test(student, by_slug_test))

        # Inactive entitlement -> False
        self.db.user_entitlements.update_many({}, {"$set": {"is_active": False}})
        self.assertFalse(UserEntitlement.has_access_to_test(student, by_slug_test))

        empty_pack_test = TestDefinition({
            "_id": ObjectId(),
            "is_free": False,
            "is_paid": True,
            "price": 199.0,
            "pack_ids": [],
        })
        calls.clear()
        with patch.object(ent_coll, "find_one", side_effect=spy_find_one):
            self.assertFalse(UserEntitlement.has_access_to_test(student, empty_pack_test))
        self.assertEqual(len(calls), 0)

    # 12. call_bhavishya_gemini retry cap
    def test_bhavishya_gemini_retry_budget_capped(self):
        observed_timeouts = []

        def fake_urlopen(req, timeout=None):
            observed_timeouts.append(timeout)
            raise urllib.error.URLError("simulated timeout")

        with patch("routes.bhavishya.get_gemini_api_keys", return_value=["k1", "k2", "k3", "k4", "k5"]), \
             patch("urllib.request.urlopen", side_effect=fake_urlopen):
            with self.assertRaises(Exception):
                call_bhavishya_gemini("Hello")

        self.assertLessEqual(len(observed_timeouts), 3)
        self.assertGreaterEqual(len(observed_timeouts), 1)
        self.assertTrue(all(t is not None and t <= 4 for t in observed_timeouts))


if __name__ == "__main__":
    unittest.main()
