import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

os.environ["TESTING"] = "1"
os.environ["MONGODB_URI"] = ""

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import app
from models.mongo import get_db, User
from models.test_series import TestPack, TestDefinition, TestAttempt


class CompanySuitesE2ETestCase(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
        self.client = app.test_client()
        self.db = get_db()
        for col in ["users", "questions", "test_definitions", "test_packs", "test_attempts"]:
            self.db[col].delete_many({})

        self.student = User({
            "name": "Placement Student",
            "email": "placement@skillrock.test",
            "role": "student",
            "is_verified": True,
            "hod_approval_status": "approved",
        })
        self.student.set_password("TestPass123!")
        self.student.save()

    def _login(self, u):
        with self.client.session_transaction() as sess:
            sess["_user_id"] = str(u.id)
            sess["_fresh"] = True

    def test_company_suites_seeded_displayed_and_playable_with_anticheat(self):
        self._login(self.student)

        # 1. /test-series auto-seeds & displays all 4 company suites
        resp = self.client.get("/test-series")
        self.assertEqual(resp.status_code, 200)
        html = resp.data.decode("utf-8")
        for title in ("Google Test Suit", "Amazon Test Suit", "TCS Test Suit", "CoCube Tests"):
            self.assertIn(title, html)

        # 2. Pack pages load with all rounds (>30 questions total per suite)
        for slug in ("google-test-suit", "amazon-test-suit", "tcs-test-suit", "cocube-tests"):
            pack = TestPack.get_by_slug(slug)
            self.assertIsNotNone(pack)
            self.assertTrue(pack.is_free)
            p_resp = self.client.get(f"/test-series/packs/{slug}")
            self.assertEqual(p_resp.status_code, 200)
            total_qs = sum(t.total_questions_count for t in pack.tests)
            self.assertGreater(total_qs, 30)

        # 3. Start Round 1 of Google Test Suit -> verify exam room & anti-cheat 4-strike cancel
        google_pack = TestPack.get_by_slug("google-test-suit")
        round1 = google_pack.tests[0]
        start_resp = self.client.post(f"/test-series/tests/{round1.slug}/start", follow_redirects=False)
        self.assertEqual(start_resp.status_code, 302)
        att = TestAttempt.get_active_attempt(str(self.student.id), str(round1.id))
        self.assertIsNotNone(att)

        room_resp = self.client.get(f"/test-series/attempts/{att.id}")
        self.assertEqual(room_resp.status_code, 200)

        # Trigger 4 focus-loss warnings (respecting 5s cooldown by backdating timestamps in DB)
        for _ in range(4):
            cur = TestAttempt.get_by_id(att.id)
            if cur.focus_loss_events:
                cur.focus_loss_events[-1]["timestamp"] = (datetime.now(timezone.utc) - timedelta(seconds=10)).isoformat()
                cur.save()
            ev = self.client.post(f"/test-series/attempts/{att.id}/focus-loss", json={
                "event_type": "visibility_hidden",
                "reason": "Switched tab",
            })
            self.assertEqual(ev.status_code, 200)

        cancelled_att = TestAttempt.get_by_id(att.id)
        self.assertEqual(cancelled_att.status, TestAttempt.STATUS_CANCELLED)


if __name__ == "__main__":
    unittest.main()
