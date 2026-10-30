#!/usr/bin/env python3
"""FactGuard Server Compatibility Wrapper.

Delegates directly to factguard.web.create_app() and run.py.
"""

from factguard.web import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
