#!/usr/bin/env python3
"""FactGuard Unified Command-Line Interface.

Usage:
    python cli.py train [--data path/to/dataset.csv]
    python cli.py predict --text "Breaking news..."
    python cli.py predict --file article.txt
    python cli.py db-inspect
    python cli.py interactive
"""

import argparse
import sys
from pathlib import Path

from config import DATABASE_PATH, FAKE_DATA_PATH, MODEL_PATH, SAMPLE_DATA_PATH, TRUE_DATA_PATH
from factguard.db.history_repo import HistoryRepository
from factguard.db.user_repo import UserRepository
from factguard.services.detector import DetectorService
from factguard.services.heuristics import HeuristicsEngine
from factguard.services.lexicons import LexiconStore
from factguard.services.ml_pipeline import MLPipeline


def cmd_train(args):
    pipeline = MLPipeline(MODEL_PATH)
    
    true_path = Path(args.true) if getattr(args, "true", None) else None
    fake_path = Path(args.fake) if getattr(args, "fake", None) else None
    data_path = Path(args.data) if getattr(args, "data", None) else None

    if not data_path and not (true_path and fake_path):
        if TRUE_DATA_PATH.exists() and FAKE_DATA_PATH.exists():
            true_path = TRUE_DATA_PATH
            fake_path = FAKE_DATA_PATH
        elif SAMPLE_DATA_PATH.exists():
            data_path = SAMPLE_DATA_PATH

    print("[FactGuard CLI] Initializing machine learning model training...")
    if true_path and fake_path:
        print(f"  * Real news dataset: {true_path}")
        print(f"  * Fake news dataset: {fake_path}")
        metrics = pipeline.train(true_path=true_path, fake_path=fake_path)
    elif data_path:
        print(f"  * Labeled CSV dataset: {data_path}")
        metrics = pipeline.train(csv_path=data_path)
    else:
        sys.exit("[FactGuard CLI] Error: No training datasets found. Place True.csv & Fake.csv or provide --data.")

    pipeline.save(MODEL_PATH)

    print(f"\n[FactGuard CLI] Training Complete on {metrics.get('dataset_desc', 'dataset')}!")
    print(f"  * Training examples:   {metrics['n_train']}")
    print(f"  * Hold-out test set:   {metrics['n_test']}")
    print(f"  * Model Hold-out Acc:  {metrics['accuracy'] * 100:.2f}%\n")
    print(metrics["report"])
    print(f"Model successfully saved to: {MODEL_PATH}")


def cmd_predict(args):
    if args.file:
        p = Path(args.file)
        if not p.exists():
            sys.exit(f"File not found: {p}")
        text = p.read_text(encoding="utf-8", errors="ignore")
    elif args.text:
        text = args.text
    else:
        sys.exit("Please specify either --text '...' or --file path/to/file.txt")

    pipeline = MLPipeline(MODEL_PATH)
    pipeline.load(MODEL_PATH)
    heuristics = HeuristicsEngine(LexiconStore())
    detector = DetectorService(pipeline, heuristics)

    result = detector.analyze(text)
    print("=" * 70)
    print("FACTGUARD ANALYSIS REPORT")
    print("=" * 70)
    print(f"Verdict:           {result['verdict']} ({result['raw_verdict']})")
    print(f"Credibility Score: {result['score']}/100")
    print(f"Fake-Likelihood:   {result['confidence_percent']}%")
    print("-" * 70)
    print(f"Summary: {result['summary']}")
    print("-" * 70)
    xai = result.get("ml_explanation") or {}
    if xai.get("token_weights"):
        print(f"XAI ({xai.get('method', 'LIME Explainer')}):")
        print(f"  * Note:   {xai.get('summary')}")
        fake_tokens = [f"{t['word']} (+{t['impact_percent']}%)" for t in xai["token_weights"] if t["polarity"] == "fake"]
        real_tokens = [f"{t['word']} (-{t['impact_percent']}%)" for t in xai["token_weights"] if t["polarity"] == "real"]
        if fake_tokens:
            print(f"  * Misinformation Drivers: {', '.join(fake_tokens[:5])}")
        if real_tokens:
            print(f"  * Credibility Drivers:    {', '.join(real_tokens[:5])}")
        print("-" * 70)
    print("Red Flags:")
    for flag in result["red_flags"]:
        print(f"  * {flag}")
    print("=" * 70)


def cmd_db_inspect(args):
    """Inspects users and analysis history records in SQLite."""
    user_repo = UserRepository(DATABASE_PATH)
    history_repo = HistoryRepository(DATABASE_PATH)

    print(f"\n[Database Inspection: {DATABASE_PATH}]")
    print("\n--- USERS ---")
    users = user_repo.list_all()
    if not users:
        print("No users registered.")
    else:
        for u in users:
            print(f"#{u['id']}  {u['username']}  (registered: {u['created_at']})")

    print("\n--- RECENT ANALYSES ---")
    history = history_repo.list_all()
    if not history:
        print("No analysis history recorded.")
    else:
        for item in history[:20]:
            print(f"ID #{item['id']} | User: {item['username'] or '(unassigned)'} | "
                  f"Verdict: {item['verdict']} | Score: {item['confidence']} | "
                  f"Date: {item['created_at']}")
            snippet = item['article'].strip().replace("\n", " ")
            print(f"   Article: {snippet[:90]}...\n")


def cmd_interactive(args):
    """Interactive loop for CLI classification."""
    pipeline = MLPipeline(MODEL_PATH)
    pipeline.load(MODEL_PATH)
    heuristics = HeuristicsEngine(LexiconStore())
    detector = DetectorService(pipeline, heuristics)

    print("=" * 70)
    print("FactGuard Interactive Prompt")
    print("Type or paste news text. Type 'exit' to quit.")
    print("=" * 70)

    while True:
        try:
            line = input("\nClaim > ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break
        if not line:
            continue
        if line.lower() in ("exit", "quit", "q"):
            print("Goodbye.")
            break
        res = detector.analyze(line)
        print(f"--> Verdict: {res['verdict']} (Score: {res['score']}/100, Fake-ness: {res['confidence_percent']}%)")
        for flag in res["red_flags"]:
            print(f"    - {flag}")


def main():
    parser = argparse.ArgumentParser(description="FactGuard Unified CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Train
    p_train = subparsers.add_parser("train", help="Train TF-IDF + Classifier model")
    p_train.add_argument("--data", help="Path to single labeled CSV dataset (text, label)")
    p_train.add_argument("--true", help="Path to True.csv news dataset")
    p_train.add_argument("--fake", help="Path to Fake.csv news dataset")
    p_train.set_defaults(func=cmd_train)

    # Predict
    p_predict = subparsers.add_parser("predict", help="Analyze news text")
    p_predict.add_argument("--text", help="Text claim")
    p_predict.add_argument("--file", help="Path to file")
    p_predict.set_defaults(func=cmd_predict)

    # DB Inspect
    p_db = subparsers.add_parser("db-inspect", help="Inspect SQLite database accounts and history")
    p_db.set_defaults(func=cmd_db_inspect)

    # Interactive
    p_inter = subparsers.add_parser("interactive", help="Interactive terminal mode")
    p_inter.set_defaults(func=cmd_interactive)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
