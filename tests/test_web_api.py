"""End-to-End API Integration tests for FactGuard Web.
"""

import json
import unittest

from factguard.web import create_app


class TestWebAPI(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-key"})
        self.client = self.app.test_client()

    def test_get_index(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"FactGuard", res.data)

    def test_unauthenticated_check_fails(self):
        res = self.client.post("/check", json={"text": "Hello"})
        self.assertEqual(res.status_code, 401)

    def test_auth_and_check_lifecycle(self):
        # 1. Signup
        username = "tester_user"
        res = self.client.post("/api/signup", json={"username": username, "password": "password123"})
        self.assertIn(res.status_code, [200, 409])  # 409 if already registered in database.db

        # 2. Login
        login_res = self.client.post("/api/login", json={"username": username, "password": "password123"})
        self.assertEqual(login_res.status_code, 200)

        # 3. Check /api/me
        me_res = self.client.get("/api/me")
        self.assertEqual(me_res.status_code, 200)
        self.assertTrue(me_res.get_json()["logged_in"])

        # 4. Run /check
        check_res = self.client.post(
            "/check",
            json={"text": "Reuters reported that economy grew 3 percent this quarter."}
        )
        self.assertEqual(check_res.status_code, 200)
        data = check_res.get_json()
        self.assertIn("score", data)
        self.assertIn("verdict", data)

        # 5. Get /history
        history_res = self.client.get("/history")
        self.assertEqual(history_res.status_code, 200)
        history_list = history_res.get_json()
        self.assertGreaterEqual(len(history_list), 1)

        # 6. Delete latest record
        latest_id = history_list[0]["id"]
        del_res = self.client.delete(f"/history/{latest_id}")
        self.assertEqual(del_res.status_code, 200)

        # 7. Logout
        logout_res = self.client.post("/api/logout")
        self.assertEqual(logout_res.status_code, 200)

        # 8. Verify /api/me is logged out
        me_after = self.client.get("/api/me")
        self.assertFalse(me_after.get_json()["logged_in"])


if __name__ == "__main__":
    unittest.main()
