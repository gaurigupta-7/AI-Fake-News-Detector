"""FactGuard Analysis Blueprint.

Handles fact checking analysis requests and article URL scraping.
"""

from flask import Blueprint, current_app, jsonify, request, session

from factguard.db.history_repo import HistoryRepository
from factguard.services.scraper import scrape_url
from factguard.web.utils import login_required

analysis_bp = Blueprint("analysis", __name__)
history_repo = HistoryRepository()


@analysis_bp.route("/check", methods=["POST"])
@login_required
def check():
    """Runs combined AI detector on user provided text and saves to user history."""
    payload = request.get_json(silent=True) or {}
    text = (payload.get("text") or "").strip()
    if not text:
        return jsonify({"error": "Provide non-empty 'text' in the JSON body."}), 400

    detector = getattr(current_app, "detector_service", None)
    if not detector:
        return jsonify({"error": "Detector service is not initialized."}), 500

    try:
        result = detector.analyze(text)
        user_id = session["user_id"]
        history_repo.save_analysis(
            user_id=user_id,
            article=text,
            verdict=result["verdict"],
            confidence=result["score"],
        )
        return jsonify({
            "score": result["score"],
            "verdict": result["verdict"],
            "summary": result["summary"],
            "claims": result["claims"],
            "red_flags": result["red_flags"],
            "sources": result["sources"],
            "ml_prediction": result.get("ml_prediction"),
            "ml_explanation": result.get("ml_explanation"),
        })
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@analysis_bp.route("/scrape", methods=["POST"])
@login_required
def scrape():
    """Scrapes sanitized plain text from a valid news article URL."""
    payload = request.get_json(silent=True) or {}
    url = (payload.get("url") or "").strip()
    if not url:
        return jsonify({"error": "Provide a non-empty 'url' in the JSON body."}), 400

    try:
        text = scrape_url(url)
        return jsonify({"text": text})
    except ValueError as val_err:
        return jsonify({"error": str(val_err)}), 400
    except Exception as exc:
        return jsonify({"error": f"Could not fetch URL: {exc}"}), 502
