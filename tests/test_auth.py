"""Unit tests for FactGuard UserRepository and HistoryRepository.
"""

import tempfile
import unittest
from pathlib import Path

from factguard.db.connection import init_db
from factguard.db.history_repo import HistoryRepository
from factguard.db.user_repo import UserRepository


class TestAuthAndRepositories(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_db.db"
        init_db(self.db_path)
        self.user_repo = UserRepository(self.db_path)
        self.history_repo = HistoryRepository(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_user_creation_and_verification(self):
        # Create user
        user = self.user_repo.create_user("alice", "secret123")
        self.assertIsNotNone(user)
        self.assertEqual(user["username"], "alice")

        # Duplicate username should return None
        duplicate = self.user_repo.create_user("alice", "anotherpass")
        self.assertIsNone(duplicate)

        # Successful verification
        verified = self.user_repo.verify_user("alice", "secret123")
        self.assertIsNotNone(verified)
        self.assertEqual(verified["id"], user["id"])

        # Invalid password
        invalid = self.user_repo.verify_user("alice", "wrongpass")
        self.assertIsNone(invalid)

    def test_history_persistence_and_deletion(self):
        user = self.user_repo.create_user("bob", "password123")
        user_id = user["id"]

        # Save analysis
        history_id = self.history_repo.save_analysis(
            user_id=user_id,
            article="Sample news article to analyze",
            verdict="REAL",
            confidence=85.0,
        )
        self.assertIsInstance(history_id, int)

        # Retrieve user history
        records = self.history_repo.get_user_history(user_id)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["verdict"], "REAL")
        self.assertEqual(records[0]["confidence"], 85.0)

        # Delete record
        deleted = self.history_repo.delete_record(user_id, history_id)
        self.assertTrue(deleted)

        # Verify list is empty
        empty_records = self.history_repo.get_user_history(user_id)
        self.assertEqual(len(empty_records), 0)


if __name__ == "__main__":
    unittest.main()
