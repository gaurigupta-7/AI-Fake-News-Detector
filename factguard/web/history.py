"""FactGuard History Blueprint.

Handles fetching and deleting analysis records for the authenticated user.
"""

from flask import Blueprint, jsonify, session

from factguard.db.history_repo import HistoryRepository
from factguard.web.utils import login_required

history_bp = Blueprint("history", __name__)
history_repo = HistoryRepository()


@history_bp.route("/history", methods=["GET"])
@login_required
def get_user_history():
    """Returns analysis records for the authenticated user."""
    try:
        user_id = session["user_id"]
        records = history_repo.get_user_history(user_id)
        return jsonify(records)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@history_bp.route("/history/<int:history_id>", methods=["DELETE"])
@login_required
def delete_user_history(history_id: int):
    """Deletes a single history record belonging to the user."""
    try:
        user_id = session["user_id"]
        deleted = history_repo.delete_record(user_id, history_id)
        if not deleted:
            return jsonify({"error": "History record not found."}), 404
        return jsonify({"message": "History record deleted successfully."})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500
