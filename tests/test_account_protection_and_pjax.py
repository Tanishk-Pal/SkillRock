import os
import sys
import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch

# Strictly isolate tests to mongomock so live production MongoDB is never touched
os.environ["MONGODB_URI"] = ""
os.environ["TESTING"] = "1"

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import models.mongo as mongo_mod
mongo_mod._db = None
mongo_mod._mongo_client = None

from app import create_app
from models.mongo import get_db, User, Notification, SwapRequest, Message
from services.storage_cleaner import purge_inactive_users, run_storage_optimization


class TestAccountProtectionAndPjax(unittest.TestCase):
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
        self.db = get_db()
        self.db.users.delete_many({"email": {"$regex": r"@protect-test\.org$"}})
        self.db.notifications.delete_many({"title": {"$regex": r"^ProtectTest"}})

    def tearDown(self):
        self.db.users.delete_many({"email": {"$regex": r"@protect-test\.org$"}})
        self.db.notifications.delete_many({"title": {"$regex": r"^ProtectTest"}})
        User._user_cache.clear()

    def _make_user(self, prefix, name="Test Student", role="student", days_old=0):
        old_dt = datetime.now(timezone.utc) - timedelta(days=days_old)
        u = User({
            "email": f"{prefix}@protect-test.org",
            "name": name,
            "role": role,
            "xp": 75,
            "last_active_at": old_dt,
            "created_at": old_dt,
        })
        u.set_password("SecretPass123!")
        u.save()
        return u

    def _login_session(self, user):
        with self.client.session_transaction() as sess:
            sess["_user_id"] = str(user.id)
            sess["_fresh"] = True

    def test_01_inactive_users_never_auto_purged_without_explicit_flag(self):
        """Old inactive student accounts must remain untouched unless allow_user_purge=True is passed."""
        u = self._make_user("old_student", days_old=200)
        uid = str(u.id)

        self.assertEqual(purge_inactive_users(days=120), 0)
        self.assertIsNotNone(User.get_by_id(uid))

        stats = run_storage_optimization(days=120)
        self.assertEqual(stats["purged_users"], 0)
        self.assertIsNotNone(User.get_by_id(uid))

    def test_02_admin_storage_clean_route_preserves_users_without_confirm(self):
        """POST /admin/maintenance/storage-clean without confirm_user_purge=PURGE must NOT delete users."""
        admin = self._make_user("admin_guard", name="Admin Guard", role="admin", days_old=0)
        old_user = self._make_user("victim_guard", name="Victim Student", role="student", days_old=300)
        self._login_session(admin)

        res = self.client.post("/admin/maintenance/storage-clean", data={"days": "120"}, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIsNotNone(User.get_by_id(str(old_user.id)))

    def test_03_login_preserves_existing_user_id_and_data(self):
        """Signing in must never recreate, overwrite IDs, or drop existing user data."""
        u = self._make_user("existing_student", name="Existing Student")
        orig_id = str(u.id)
        orig_hash = u.password_hash

        res = self.client.post("/signin", data={"email": u.email, "password": "SecretPass123!"}, follow_redirects=False)
        self.assertIn(res.status_code, (200, 302))

        reloaded = User.get_by_email(u.email)
        self.assertIsNotNone(reloaded)
        self.assertEqual(str(reloaded.id), orig_id)
        self.assertEqual(reloaded.password_hash, orig_hash)
        self.assertEqual(reloaded.xp, 75)

    def test_04_pjax_returns_partial_payload_while_full_load_stays_complete(self):
        """Full requests return full HTML; SkillRock-SPA Pjax requests return lightweight fragment with page scripts."""
        u = self._make_user("nav_student", name="Nav Student")
        self._login_session(u)

        full_res = self.client.get("/learning/courses")
        self.assertEqual(full_res.status_code, 200)
        full_html = full_res.get_data(as_text=True)
        self.assertIn("<!DOCTYPE html>", full_html)
        self.assertIn("ski-floating-container", full_html)
        self.assertIn("Vary", full_res.headers)
        self.assertIn("X-Requested-With", full_res.headers["Vary"])

        for route, marker in [
            ("/learning/courses", "applyFilters"),
            ("/discover", "applyStudentFilters"),
            ("/dashboard", "livePageContent"),
            ("/profile", "livePageContent"),
        ]:
            pjax_res = self.client.get(route, headers={"X-Requested-With": "SkillRock-SPA"})
            self.assertEqual(pjax_res.status_code, 200, f"Failed Pjax on {route}")
            pjax_html = pjax_res.get_data(as_text=True)
            self.assertIn("skillrockPjaxPayload", pjax_html)
            self.assertIn("pjaxScriptNodes", pjax_html)
            self.assertIn(marker, pjax_html)
            self.assertNotIn("<!DOCTYPE html>", pjax_html)
            self.assertNotIn("ski-floating-container", pjax_html)
            self.assertLess(len(pjax_res.data), len(full_res.data))

    def test_05_pjax_skips_global_notification_and_message_queries(self):
        """Context processor must skip global badge/notification queries during Pjax partial navigation."""
        u = self._make_user("ctx_student", name="Ctx Student")
        self._login_session(u)

        with patch.object(SwapRequest, "count", return_value=0) as mock_swap, \
             patch.object(Message, "count_unread", return_value=0) as mock_msg, \
             patch.object(Notification, "count_unread", return_value=0) as mock_ncnt, \
             patch.object(Notification, "find_by_recipient", return_value=[]) as mock_nlist:

            res_pjax = self.client.get("/discover", headers={"X-Requested-With": "SkillRock-SPA"})
            self.assertEqual(res_pjax.status_code, 200)
            self.assertEqual(mock_swap.call_count, 0)
            self.assertEqual(mock_msg.call_count, 0)
            self.assertEqual(mock_ncnt.call_count, 0)
            self.assertEqual(mock_nlist.call_count, 0)

            res_full = self.client.get("/discover")
            self.assertEqual(res_full.status_code, 200)
            self.assertGreaterEqual(mock_swap.call_count, 1)
            self.assertGreaterEqual(mock_msg.call_count, 1)
            self.assertGreaterEqual(mock_ncnt.call_count, 1)
            self.assertGreaterEqual(mock_nlist.call_count, 1)

    def test_06_notifications_privacy_and_no_duplicate_prefetch_in_base(self):
        """Notifications remain strictly scoped to recipient, and duplicate link prefetch is absent in base.html."""
        alice = self._make_user("alice_priv", name="Alice Private")
        bob = self._make_user("bob_priv", name="Bob Private")

        Notification.notify(
            recipient_id=str(alice.id),
            sender_id=str(bob.id),
            notif_type="follow_request",
            title="ProtectTest Alice Only",
            message="Secret notification for Alice only",
        )

        # Bob must NOT see Alice's notification
        self._login_session(bob)
        bob_res = self.client.get("/learning/courses")
        bob_html = bob_res.get_data(as_text=True)
        self.assertNotIn("Secret notification for Alice only", bob_html)

        # Check duplicate prefetch code is removed from base shell while SkillRockRouter handles it
        self.assertNotIn('pre.rel = "prefetch"', bob_html)
        router_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static", "js", "skillrock_router.js"))
        with open(router_path, "r", encoding="utf-8") as f:
            router_js = f.read()
        self.assertIn("inFlightPrefetches", router_js)
        self.assertIn("skillrock:navigated", router_js)


if __name__ == "__main__":
    unittest.main()
