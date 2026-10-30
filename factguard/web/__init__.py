"""FactGuard Web Application Factory.
"""

from pathlib import Path
from typing import Optional

from flask import Flask, send_from_directory

from config import (
    FAKE_DATA_PATH,
    MODEL_PATH,
    SAMPLE_DATA_PATH,
    STATIC_DIR,
    TRUE_DATA_PATH,
    get_secret_key,
)
from factguard.db.connection import init_db
from factguard.services.detector import DetectorService
from factguard.services.heuristics import HeuristicsEngine
from factguard.services.lexicons import LexiconStore
from factguard.services.ml_pipeline import MLPipeline
from factguard.web.analysis import analysis_bp
from factguard.web.auth import auth_bp
from factguard.web.history import history_bp


def create_app(test_config: Optional[dict] = None) -> Flask:
    """Application factory for FactGuard."""
    app = Flask(
        __name__,
        static_folder=str(STATIC_DIR),
        static_url_path="",
    )

    if test_config:
        app.config.update(test_config)
    else:
        app.secret_key = get_secret_key()

    # Initialize SQLite database schema
    init_db()

    # Initialize Detection Engine
    lexicons = LexiconStore()
    heuristics = HeuristicsEngine(lexicons)
    ml_pipeline = MLPipeline(MODEL_PATH)

    if MODEL_PATH.exists():
        ml_pipeline.load(MODEL_PATH)
    elif TRUE_DATA_PATH.exists() and FAKE_DATA_PATH.exists():
        print("[app] Training ML model on True.csv and Fake.csv dataset...")
        ml_pipeline.train(true_path=TRUE_DATA_PATH, fake_path=FAKE_DATA_PATH)
        ml_pipeline.save(MODEL_PATH)
        print("[app] Training complete.")
    elif SAMPLE_DATA_PATH.exists():
        print("[app] Training ML model on bundled dataset...")
        ml_pipeline.train(SAMPLE_DATA_PATH)
        ml_pipeline.save(MODEL_PATH)
        print("[app] Training complete.")

    app.detector_service = DetectorService(ml_pipeline, heuristics)

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(history_bp)

    @app.route("/")
    def index():
        return send_from_directory(STATIC_DIR, "index.html")

    return app
