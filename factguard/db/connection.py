"""FactGuard Database Connection and Lifecycle Management.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional

from config import DATABASE_PATH

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


@contextmanager
def get_db(db_path: Optional[Path] = None) -> Generator[sqlite3.Connection, None, None]:
    """Provides a transactional SQLite database connection context."""
    target_path = db_path or DATABASE_PATH
    conn = sqlite3.connect(str(target_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Optional[Path] = None) -> None:
    """Initializes tables and ensures schema migrations are applied."""
    target_path = db_path or DATABASE_PATH
    with get_db(target_path) as conn:
        if SCHEMA_PATH.exists():
            schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
            conn.executescript(schema_sql)

        # Migration safety net for older databases without user_id
        cursor = conn.execute("PRAGMA table_info(analysis_history)")
        columns = [row["name"] for row in cursor.fetchall()]
        if columns and "user_id" not in columns:
            conn.execute("ALTER TABLE analysis_history ADD COLUMN user_id INTEGER")
