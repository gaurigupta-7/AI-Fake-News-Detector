# FactGuard Project Architecture & Redesign Plan

## 1. Executive Summary & Architectural Audit

The current codebase is functional but suffers from monolithic file designs, data bloat inside source code, tight coupling between layers, and redundant file duplicates. This plan proposes a modern, modular, and maintainable architecture that makes the system **easy to read, refine, manipulate, and build**.

### Current Pain Points Identified

| Component | Current State | Problems / Inefficiencies |
| :--- | :--- | :--- |
| **Project Root & Folders** | Root contains duplicates: `factguard/factguard/`, `factguard.zip`, root duplicate `index.html`. | Bloat, confusion over single source of truth, risk of editing wrong files. |
| **`fake_news_detector.py`** | **2.5 MB** single file! Lines 213–1220 are ~1,000 lines of raw news text strings hardcoded into Python source arrays. | Severe file bloat, slow IDE indexing, unmaintainable training data management. |
| **`app.py`** | 397 lines mixing DB queries, schema creation, session setup, auth endpoints, ML invocation, web scraping, and static file serving. | Violates Single Responsibility Principle; difficult to test, extend, or maintain. |
| **Database Access** | Ad-hoc SQLite connection creation and raw queries duplicated in each function. | No centralized connection lifecycle, error recovery, or data abstraction. |
| **Heuristics & Data** | Clickbait words, emotional terms, regex patterns, and domain lists hardcoded inside code. | Cannot update dictionaries or thresholds without editing core logic code. |
| **Frontend** | Monolithic `static/index.html` (1,174 lines) with embedded styles, config, SVG, and 600 lines of inline JavaScript. | Tightly coupled DOM manipulation, no module separation for API, UI, or Auth. |

---

## 2. Proposed Target Architecture

```mermaid
graph TD
    subgraph Client ["Frontend (static/ & templates/)"]
        HTML["index.html (Semantic Structure)"]
        CSS["css/style.css (Design System & Theme)"]
        JS_APP["js/app.js (Event Orchestration)"]
        JS_API["js/api.js (Centralized Client API)"]
        JS_UI["js/ui.js (DOM, Animations, Toasts)"]
        JS_AUTH["js/auth.js (Session & Auth Gate)"]
    end

    subgraph API_Layer ["API & Web Layer (factguard/web/)"]
        AppFactory["create_app() (Application Factory)"]
        AuthBP["auth_bp (/api/login, /api/signup, /api/logout, /api/me)"]
        AnalysisBP["analysis_bp (/check, /scrape)"]
        HistoryBP["history_bp (/history, /history/<id>)"]
        Middleware["auth_required & Error Handlers"]
    end

    subgraph Service_Layer ["Core Services & Detection Engine (factguard/services/)"]
        DetectorService["DetectorService (Hybrid Scorer)"]
        MLService["MLPipeline (TF-IDF + Classifier)"]
        HeuristicsService["HeuristicsEngine (Rules & Signals)"]
        ScraperService["WebScraper (Sanitized HTML Extraction)"]
        Lexicons["LexiconStore (JSON: Clickbait, Domains, Sentiment)"]
    end

    subgraph Data_Layer ["Storage & Data Access (factguard/db/)"]
        DBConn["Database Context Manager (SQLite)"]
        UserRepo["UserRepository"]
        HistoryRepo["HistoryRepository"]
        Schemas["Data Models / Type Dictionaries"]
    end

    Client -->|JSON REST Requests| API_Layer
    API_Layer --> Middleware
    API_Layer --> Service_Layer
    API_Layer --> Data_Layer
    Service_Layer --> Lexicons
    Data_Layer -->|SQLite3| SQLite[(database.db)]
```

---

## 3. Proposed Directory Structure

```text
THE FINAL MINI PROJECT/
├── config.py                      # Centralized configuration (paths, secret keys, thresholds)
├── run.py                         # Clean entry point to launch the web application
├── cli.py                         # Unified command-line interface (train, eval, db-inspect)
├── requirements.txt               # Locked and documented Python dependencies
├── README.md                      # Comprehensive documentation and setup guide
│
├── data/                          # Standalone data storage (not embedded in code)
│   ├── sample_dataset.csv         # Clean dataset file for initial training
│   └── lexicons/                  # Clean JSON dictionaries for rules
│       ├── clickbait.json         # Clickbait phrases and weights
│       ├── emotional_words.json   # Emotion-inducing vocabulary
│       ├── suspicious_patterns.json # Regex expressions for vague sourcing
│       └── domains.json           # Known low & high credibility domain lists
│
├── factguard/                     # Main Python application package
│   ├── __init__.py                # Package initializer
│   │
│   ├── db/                        # Data access layer
│   │   ├── __init__.py
│   │   ├── connection.py          # SQLite connection manager & migrations
│   │   ├── schema.sql             # SQL schema definitions for users and history
│   │   ├── user_repo.py           # User creation, lookup, and password verification
│   │   └── history_repo.py        # Analysis history save, list, and delete
│   │
│   ├── services/                  # Business & ML logic
│   │   ├── __init__.py
│   │   ├── detector.py            # High-level FactGuard detection coordinator
│   │   ├── ml_pipeline.py         # Scikit-learn TF-IDF + LogisticRegression pipeline
│   │   ├── heuristics.py          # Rule-based pattern matching and scoring
│   │   ├── scraper.py             # URL content extractor and text cleaner
│   │   └── lexicons.py            # Loader and cacher for JSON lexicon data
│   │
│   └── web/                       # Web routing and presentation layer
│       ├── __init__.py            # create_app() factory
│       ├── auth.py                # Authentication blueprint (/api/auth)
│       ├── analysis.py            # Fact checking & scraping blueprint
│       ├── history.py             # User history blueprint
│       └── utils.py               # Session helpers and decorators
│
├── static/                        # Frontend assets
│   ├── css/
│   │   ├── main.css               # Core styling, variables, glassmorphism, glows
│   │   └── components.css         # Badges, circular score gauge, modals, toasts
│   ├── js/
│   │   ├── api.js                 # Centralized fetch wrapper (auth, check, history, scrape)
│   │   ├── auth.js                # Login/signup gate, session state, logout
│   │   ├── ui.js                  # Score circle animation, toasts, tabs, notifications
│   │   └── app.js                 # Event listeners and app initialization
│   ├── assets/
│   │   ├── image.png              # Background graphic
│   │   └── shield.svg             # Vector shield icon / watermark
│   └── index.html                 # Clean, readable, semantic HTML layout
│
└── tests/                         # Automated unit tests
    ├── test_heuristics.py         # Heuristic engine tests
    ├── test_detector.py           # Combined scoring tests
    └── test_auth.py               # Auth & session tests
```

---

## 4. Key Architectural Improvements

### 1. Stripping 2.5 MB of Hardcoded Text from Code
- Move all sample text data into `data/sample_dataset.csv`.
- Move clickbait lists, emotional phrases, and domain ratings into `data/lexicons/*.json`.
- `fake_news_detector.py` drops from **2.5 MB to ~15 KB**, loading instantly and making the code effortlessly readable and editable.

### 2. Separation of Concerns (Backend)
- **Database Layer**: Centralized `get_db()` context manager handles connection opening, committing, and closing safely without resource leaks.
- **Service Layer**: `DetectorService` combines `MLPipeline` and `HeuristicsEngine` with configurable weights (`0.65` ML / `0.35` heuristics) defined in `config.py`.
- **API Blueprints**: Modular Flask blueprints isolate Authentication, Fact Checking, and History management.

### 3. Modular Frontend Architecture
- Separate the massive `1,174`-line HTML file into:
  - **`index.html`**: Clean semantic markup without bloated inline JS and CSS.
  - **`css/main.css`**: Standalone styling with preserved dark-mode glassmorphic aesthetics.
  - **`js/api.js`**, **`js/auth.js`**, **`js/ui.js`**, **`js/app.js`**: Modular JavaScript where each file does exactly one job.

### 4. Repository Cleanup
- Delete accidental nested directory `factguard/factguard/`.
- Remove redundant root `index.html` (retaining `static/index.html`).
- Remove obsolete `factguard.zip` archive.

---

## 5. Step-by-Step Implementation Roadmap

1. **Phase 1: Housekeeping & Asset Extraction**
   - Clean up duplicate files (`factguard/factguard/`, redundant `index.html`, `factguard.zip`).
   - Extract hardcoded lexicon datasets (clickbait, emotions, domains) into clean JSON files under `data/lexicons/`.
   - Ensure `sample_dataset.csv` contains all necessary training records without duplicating them in Python source.

2. **Phase 2: Database & Data Access Layer**
   - Create `factguard/db/` with `connection.py`, `schema.sql`, `user_repo.py`, and `history_repo.py`.
   - Implement thread-safe context managers for SQLite transactions.
   - Verify compatibility with existing `database.db`.

3. **Phase 3: Core Service & Detection Engine**
   - Build `factguard/services/lexicons.py` to load heuristic dictionaries.
   - Refactor `heuristics.py` to be pure, fast, and testable.
   - Refactor `ml_pipeline.py` to cleanly train, save, load, and evaluate models.
   - Build `detector.py` as the unified facade providing the `analyze()` API.
   - Refactor `scraper.py` for safe web fetching and HTML extraction.

4. **Phase 4: Web Application & API Factory**
   - Implement `config.py` for environment-driven settings.
   - Implement Flask application factory `create_app()` in `factguard/web/`.
   - Implement blueprints: `auth.py`, `analysis.py`, `history.py`.
   - Create `run.py` as the server launch script and `cli.py` for CLI training/testing.

5. **Phase 5: Frontend Modularization**
   - Deconstruct `static/index.html` into clean semantic HTML, `static/css/`, and `static/js/` modules (`api.js`, `auth.js`, `ui.js`, `app.js`).
   - Maintain the identical dark-mode cyber aesthetic, animations, and responsive layout while making the code 10x easier to read and modify.

6. **Phase 6: Verification & Validation**
   - Run unit tests to verify:
     - Auth: signup, login, session check, logout.
     - ML & Heuristics: model loading, prediction output, rule trigger validation.
     - History: adding records, listing by user, deleting.
     - URL Scraper: fetching and sanitization.
   - Verify server startup and browser UI responsiveness.

---

## 6. Feedback & Approval Request

Please review this proposed architecture and plan. Once you approve, we will begin the refactoring step by step.
