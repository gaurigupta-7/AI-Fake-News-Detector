"""FactGuard Analysis History Repository.
"""

from pathlib import Path
from typing import Dict, List, Optional

from factguard.db.connection import get_db


class HistoryRepository:
    """Manages persistence of user fact-checking analyses."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path

    def save_analysis(
        self, user_id: int, article: str, verdict: str, confidence: float
    ) -> int:
        """Saves a new analysis record and returns the new record ID."""
        with get_db(self.db_path) as conn:
            cursor = conn.execute(
                """INSERT INTO analysis_history (user_id, article, verdict, confidence)
                   VALUES (?, ?, ?, ?)""",
                (user_id, article, verdict, confidence),
            )
            return cursor.lastrowid

    def get_user_history(self, user_id: int) -> List[Dict[str, any]]:
        """Retrieves all analysis history records for a given user, newest first."""
        with get_db(self.db_path) as conn:
            rows = conn.execute(
                """SELECT id, article, verdict, confidence, created_at
                   FROM analysis_history
                   WHERE user_id = ?
                   ORDER BY id DESC""",
                (user_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def delete_record(self, user_id: int, history_id: int) -> bool:
        """Deletes a history record belonging to the user. Returns True if deleted."""
        with get_db(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM analysis_history WHERE id = ? AND user_id = ?",
                (history_id, user_id),
            )
            return cursor.rowcount > 0

    def list_all(self) -> List[Dict[str, any]]:
        """Lists all history records with user information (used by CLI inspect)."""
        with get_db(self.db_path) as conn:
            rows = conn.execute(
                """SELECT h.id, h.article, h.verdict, h.confidence, h.created_at,
                          u.username AS username
                   FROM analysis_history h
                   LEFT JOIN users u ON u.id = h.user_id
                   ORDER BY h.id DESC"""
            ).fetchall()
            return [dict(r) for r in rows]
