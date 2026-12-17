import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from modules import authentication


class AuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "users.db"
        self.database_patch = patch.object(
            authentication, "DB_PATH", self.database_path
        )
        self.database_patch.start()

    def tearDown(self):
        self.database_patch.stop()
        self.temp_dir.cleanup()

    def test_first_account_is_admin_and_directory_excludes_passwords(self):
        authentication.create_users_table()
        registered, _ = authentication.register_user(
            "First User", "first@example.com", "first-password"
        )
        self.assertTrue(registered)

        first_user = authentication.login_user(
            "first@example.com", "first-password"
        )
        self.assertEqual(first_user["role"], "Admin")

        registered, _ = authentication.register_user(
            "Second User", "second@example.com", "second-password"
        )
        self.assertTrue(registered)
        second_user = authentication.login_user(
            "second@example.com", "second-password"
        )
        self.assertEqual(second_user["role"], "User")

        directory = authentication.get_user_directory()
        self.assertEqual(len(directory), 2)
        self.assertTrue(all("password" not in user for user in directory))
        self.assertTrue(all(user["created_at"] for user in directory))

    def test_migrates_existing_user_table_and_promotes_first_account(self):
        conn = sqlite3.connect(self.database_path)
        try:
            conn.execute(
                """
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password BLOB NOT NULL
                )
                """
            )
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                ("Existing User", "existing@example.com", b"legacy-hash"),
            )
            conn.commit()
        finally:
            conn.close()

        authentication.create_users_table()
        profile = authentication.get_user_profile(1)

        self.assertEqual(profile["role"], "Admin")
        self.assertEqual(profile["status"], "Active")
        self.assertTrue(profile["created_at"])


if __name__ == "__main__":
    unittest.main()
