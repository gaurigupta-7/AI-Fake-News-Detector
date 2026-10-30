"""FactGuard Centralized Configuration.

Manages application paths, secret keys, model configuration, and detection weights.
"""

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Data and Assets
DATA_DIR = BASE_DIR / "data"
LEXICONS_DIR = DATA_DIR / "lexicons"
SAMPLE_DATA_PATH = DATA_DIR / "sample_dataset.csv"
LEGACY_SAMPLE_DATA_PATH = BASE_DIR / "sample_dataset.csv"
TRUE_DATA_PATH = BASE_DIR / "True.csv"
FAKE_DATA_PATH = BASE_DIR / "Fake.csv"
WELFAKE_PATH = DATA_DIR / "welfake.parquet"
INTERNET_BENCHMARK_PATH = DATA_DIR / "internet_benchmark_dataset.csv"
MODEL_PATH = BASE_DIR / "fake_news_model.pkl"
DATABASE_PATH = BASE_DIR / "database.db"
STATIC_DIR = BASE_DIR / "static"
SECRET_KEY_PATH = BASE_DIR / ".secret_key"

# Detection Engine Weights & Thresholds
ML_WEIGHT = 0.65
HEURISTIC_WEIGHT = 0.35

VERDICT_MAP = {
    "LIKELY FAKE": "FAKE",
    "UNCERTAIN / NEEDS VERIFICATION": "UNVERIFIED",
    "LIKELY REAL": "REAL",
}

# Trusted Fallback News Sources
FALLBACK_SOURCES = [
    "Reuters",
    "Associated Press",
    "BBC",
    "PTI (Press Trust of India)",
]


def get_secret_key() -> str:
    """Retrieves or initializes a persistent secret key."""
    env_key = os.environ.get("FACTGUARD_SECRET_KEY")
    if env_key:
        return env_key

    if SECRET_KEY_PATH.exists():
        key = SECRET_KEY_PATH.read_text(encoding="utf-8").strip()
        if key:
            return key

    key = secrets.token_hex(32)
    SECRET_KEY_PATH.write_text(key, encoding="utf-8")
    return key
