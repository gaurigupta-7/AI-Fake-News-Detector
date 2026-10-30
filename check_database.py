"""Quick offline viewer for database.db -- prints every saved account and
every saved analysis (with the username that ran it), newest first.

Usage:
    python3 check_database.py
"""

import sqlite3

conn = sqlite3.connect("database.db")
conn.row_factory = sqlite3.Row

print("\n===== USERS =====\n")
users = conn.execute("SELECT id, username, created_at FROM users ORDER BY id").fetchall()
if not users:
    print("No accounts yet.")
else:
    for u in users:
        print(f"#{u['id']}  {u['username']}  (created {u['created_at']})")

print("\n===== ANALYSIS HISTORY =====\n")
rows = conn.execute("""
    SELECT h.id, h.article, h.verdict, h.confidence, h.created_at,
           u.username AS username
    FROM analysis_history h
    LEFT JOIN users u ON u.id = h.user_id
    ORDER BY h.id DESC
""").fetchall()

if not rows:
    print("No history found in database.")
else:
    for row in rows:
        print("ID:", row["id"])
        print("User:", row["username"] or "(unassigned / older entry)")
        print("Article:", row["article"])
        print("Verdict:", row["verdict"])
        print("Confidence:", row["confidence"])
        print("Created:", row["created_at"])
        print("-" * 50)

conn.close()
