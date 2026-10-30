"""FactGuard User Data Repository.
"""

import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

from werkzeug.security import check_password_hash, generate_password_hash

from factguard.db.connection import get_db


class UserRepository:
    """Encapsulates authentication and user persistence."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path

    def create_user(self, username: str, password: str) -> Optional[Dict[str, any]]:
        """Creates a new user with hashed password. Returns user dict or None if username exists."""
        try:
            with get_db(self.db_path) as conn:
                hashed = generate_password_hash(password)
                cursor = conn.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, hashed),
                )
                user_id = cursor.lastrowid
                return {"id": user_id, "username": username}
        except sqlite3.IntegrityError:
            return None

    def verify_user(self, username: str, password: str) -> Optional[Dict[str, any]]:
        """Verifies username and password. Returns user dict on success, None otherwise."""
        with get_db(self.db_path) as conn:
            row = conn.execute(
                "SELECT id, username, password_hash FROM users WHERE username = ?",
                (username,),
            ).fetchone()
            if row and check_password_hash(row["password_hash"], password):
                return {"id": row["id"], "username": row["username"]}
            return None

    def get_by_id(self, user_id: int) -> Optional[Dict[str, any]]:
        """Finds user by ID."""
        with get_db(self.db_path) as conn:
            row = conn.execute(
                "SELECT id, username, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_by_username(self, username: str) -> Optional[Dict[str, any]]:
        """Finds user by username."""
        with get_db(self.db_path) as conn:
            row = conn.execute(
                "SELECT id, username, created_at FROM users WHERE username = ?",
                (username,),
            ).fetchone()
            return dict(row) if row else None

    def list_all(self) -> List[Dict[str, any]]:
        """Lists all registered users."""
        with get_db(self.db_path) as conn:
            rows = conn.execute(
                "SELECT id, username, created_at FROM users ORDER BY id ASC"
            ).fetchall()
            return [dict(r) for r in rows]
