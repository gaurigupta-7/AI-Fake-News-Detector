"""FactGuard Web Utilities and Middleware.
"""

from functools import wraps
from typing import Callable, Optional

from flask import jsonify, session


def login_required(view: Callable) -> Callable:
    """Decorator ensuring that a user session exists before handling requests."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Please log in first."}), 401
        return view(*args, **kwargs)

    return wrapped


def get_current_user_id() -> Optional[int]:
    """Helper to get user_id from session."""
    return session.get("user_id")
