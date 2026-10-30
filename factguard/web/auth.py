"""FactGuard Authentication Blueprint.

Handles user signup, login, session inspection, and logout.
"""

from flask import Blueprint, jsonify, request, session

from factguard.db.user_repo import UserRepository

auth_bp = Blueprint("auth", __name__)
user_repo = UserRepository()


@auth_bp.route("/api/signup", methods=["POST"])
def signup():
    """Registers a new user account."""
    payload = request.get_json(silent=True) or {}
    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""

    if len(username) < 3:
        return jsonify({"error": "Username must be at least 3 characters."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400

    user = user_repo.create_user(username, password)
    if not user:
        return jsonify({"error": "That username is already taken."}), 409

    session["user_id"] = user["id"]
    session["username"] = user["username"]
    return jsonify({"message": "Account created.", "username": user["username"]})


@auth_bp.route("/api/login", methods=["POST"])
def login():
    """Authenticates credentials and establishes session."""
    payload = request.get_json(silent=True) or {}
    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""

    user = user_repo.verify_user(username, password)
    if not user:
        return jsonify({"error": "Invalid username or password."}), 401

    session["user_id"] = user["id"]
    session["username"] = user["username"]
    return jsonify({"message": "Logged in.", "username": user["username"]})


@auth_bp.route("/api/logout", methods=["POST"])
def logout():
    """Terminates session."""
    session.clear()
    return jsonify({"message": "Logged out."})


@auth_bp.route("/api/me", methods=["GET"])
def me():
    """Returns currently authenticated user status."""
    if "user_id" in session:
        return jsonify({"logged_in": True, "username": session.get("username")})
    return jsonify({"logged_in": False})
