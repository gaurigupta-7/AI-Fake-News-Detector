# FactGuard 2.0 — Modular AI Fake News Detection Platform

FactGuard is a modular AI fact-checking and misinformation detection platform. It combines a natural language processing heuristic engine with machine learning (TF-IDF + Logistic Regression) and local SQLite persistence for user accounts and personal verification history.

---

## Architecture Overview

```text
THE FINAL MINI PROJECT/
├── config.py                      # Centralized configuration (paths, secret keys, thresholds)
├── run.py                         # Clean entry point to launch the web application
├── app.py                         # Backwards-compatible launch wrapper
├── cli.py                         # Unified command-line interface (train, eval, db-inspect)
├── fake_news_detector.py          # Clean CLI / import facade (< 5 KB, zero data bloat)
├── requirements.txt               # Locked dependencies (flask, scikit-learn)
├── README.md                      # Project documentation
│
├── data/                          # Clean data directory
│   ├── sample_dataset.csv         # Labeled balanced dataset (text, label)
│   └── lexicons/                  # Clean JSON dictionaries for rules
│       ├── clickbait.json         # Clickbait phrases
│       ├── emotional_words.json   # Emotion-inducing vocabulary
│       ├── suspicious_patterns.json # Regex expressions for vague sourcing
│       └── domains.json           # Known low & high credibility domain lists
│
├── factguard/                     # Application Package
│   ├── db/                        # Data access layer
│   │   ├── connection.py          # SQLite connection manager & migrations
│   │   ├── schema.sql             # SQL schema definitions for users and history
│   │   ├── user_repo.py           # User creation, lookup, and password hashing
│   │   └── history_repo.py        # Analysis history save, list, and delete
│   │
│   ├── services/                  # Business & ML logic
│   │   ├── detector.py            # High-level FactGuard detection coordinator
│   │   ├── ml_pipeline.py         # TF-IDF + LogisticRegression pipeline
│   │   ├── heuristics.py          # Rule-based pattern matching and scoring
│   │   ├── scraper.py             # URL content extractor and text cleaner
│   │   └── lexicons.py            # Loader and cacher for JSON lexicon data
│   │
│   └── web/                       # Web routing and presentation layer
│       ├── __init__.py            # create_app() application factory
│       ├── auth.py                # Authentication blueprint (/api/auth)
│       ├── analysis.py            # Fact checking & scraping blueprint (/check, /scrape)
│       ├── history.py             # User history blueprint (/history)
│       └── utils.py               # Session helpers and decorators
│
├── static/                        # Frontend assets
│   ├── css/
│   │   ├── main.css               # Core styling, variables, glassmorphism, glows
│   │   └── components.css         # Badges, circular score gauge, toasts, animations
│   ├── js/
│   │   ├── api.js                 # Centralized fetch wrapper (auth, check, history, scrape)
│   │   ├── ui.js                  # Score circle animation, toasts, tabs, notifications
│   │   ├── auth.js                # Login/signup gate, session state, logout
│   │   └── app.js                 # Event listeners and app initialization
│   ├── image.png                  # Background graphic
│   └── index.html                 # Clean, semantic HTML layout (< 350 lines)
│
└── tests/                         # Automated unit & integration tests
    ├── test_heuristics.py         # Heuristic engine tests
    ├── test_detector.py           # Combined scoring tests
    ├── test_auth.py               # Repository and auth tests
    └── test_web_api.py            # End-to-end Flask API tests
```

---

## Quickstart

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Web Application
```bash
python run.py
```
*(or `python app.py`)*

Then open **http://127.0.0.1:5000** in your browser.

---

## Command Line Interface (CLI)

FactGuard includes a unified CLI tool (`cli.py`):

### Train the ML Model
```bash
# Train on bundled clean dataset
python cli.py train

# Or train on your own CSV dataset (columns: text, label)
python cli.py train --data path/to/dataset.csv
```

### Predict & Classify News
```bash
# Classify a claim directly
python cli.py predict --text "Scientists publish study on Mars geology in Nature journal."

# Classify an article from a file
python cli.py predict --file article.txt
```

### Interactive Terminal Mode
```bash
python cli.py interactive
```

### Inspect Database (Users & Saved Analyses)
```bash
python cli.py db-inspect
```

---

## Running Automated Tests

Run the full automated test suite:
```bash
python -m unittest discover tests
```
All 14 tests covering heuristics, machine learning, user authentication, SQLite repositories, and web endpoints will execute and validate the system.

---

## Key Improvements in Version 2.0

1. **Stripped 2.5 MB of Hardcoded Text from Source Code**: Removed ~1,000 lines of raw text strings from Python code into `data/sample_dataset.csv` and `data/lexicons/*.json`.
2. **Layered Architecture**: Clear separation of concerns between Database (`factguard.db`), Services (`factguard.services`), and Web (`factguard.web`).
3. **Modular Frontend**: Decoupled the 1,174-line HTML file into clean semantic HTML, dedicated CSS modules (`main.css`, `components.css`), and dedicated JS modules (`api.js`, `ui.js`, `auth.js`, `app.js`).
4. **Repository Cleanup**: Removed redundant duplicate directories (`factguard/factguard/`), duplicate root `index.html`, and `factguard.zip`.
5. **Full Backward Compatibility & Zero Data Loss**: Existing SQLite `database.db` user accounts and history are preserved and accessible.
