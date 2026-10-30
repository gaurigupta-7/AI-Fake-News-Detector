#!/usr/bin/env python3
"""FactGuard Web Server Entry Point.

Usage:
    python run.py
"""

from config import DATABASE_PATH
from factguard.web import create_app

app = create_app()

if __name__ == "__main__":
    print(f"[FactGuard] Starting server...")
    print(f"[FactGuard] Database: {DATABASE_PATH}")
    print(f"[FactGuard] Web App: http://127.0.0.1:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)
