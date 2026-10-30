#!/usr/bin/env python3
"""FactGuard CLI and Backward-Compatible Detector Interface.

Refactored to delegate core logic to factguard.services and factguard.db.
"""

import argparse
import sys
from pathlib import Path

from config import FAKE_DATA_PATH, MODEL_PATH, SAMPLE_DATA_PATH, TRUE_DATA_PATH
from factguard.services.detector import DetectorService
from factguard.services.heuristics import HeuristicsEngine
from factguard.services.lexicons import LexiconStore
from factguard.services.ml_pipeline import MLPipeline, clean_text


def ensure_sample_dataset_file():
    """Ensures sample dataset exists in data/ or root."""
    if not SAMPLE_DATA_PATH.exists():
        legacy_path = Path(__file__).resolve().parent / "sample_dataset.csv"
        if legacy_path.exists():
            SAMPLE_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
            SAMPLE_DATA_PATH.write_bytes(legacy_path.read_bytes())


class FakeNewsDetector:
    """Backward-compatible wrapper around DetectorService."""

    def __init__(self):
        self.ml_pipeline = MLPipeline(MODEL_PATH)
        self.heuristics = HeuristicsEngine(LexiconStore())
        self.detector = DetectorService(self.ml_pipeline, self.heuristics)
        self.pipeline = self.ml_pipeline.pipeline
        self.trained = False

    def build_pipeline(self):
        return self.ml_pipeline.build_pipeline()

    def train(self, csv_path: Optional[Path] = None, true_path: Optional[Path] = None, fake_path: Optional[Path] = None, test_size=0.2, random_state=42):
        res = self.ml_pipeline.train(csv_path=csv_path, true_path=true_path, fake_path=fake_path, test_size=test_size, random_state=random_state)
        self.pipeline = self.ml_pipeline.pipeline
        self.trained = self.ml_pipeline.is_trained
        return res

    def save(self, path: Path = MODEL_PATH):
        self.ml_pipeline.save(path)

    def load(self, path: Path = MODEL_PATH):
        success = self.ml_pipeline.load(path)
        self.pipeline = self.ml_pipeline.pipeline
        self.trained = success
        return success

    def ml_predict(self, text: str):
        return self.ml_pipeline.predict_proba(text)

    def analyze(self, text: str) -> dict:
        return self.detector.analyze(text)


def format_report(text: str, result: dict) -> str:
    lines = []
    lines.append("=" * 70)
    snippet = text.strip().replace("\n", " ")
    lines.append("TEXT:  " + (snippet[:120] + ("..." if len(snippet) > 120 else "")))
    lines.append("-" * 70)
    lines.append(f"VERDICT:     {result.get('raw_verdict', result['verdict'])}")
    lines.append(f"CONFIDENCE:  {result['confidence_percent']}%  (fake-ness score)")
    if result["ml_prediction"]:
        lines.append(
            f"ML MODEL:    P(fake)={result['ml_prediction']['p_fake']:.2f}  "
            f"P(real)={result['ml_prediction']['p_real']:.2f}"
        )
        xai = result.get("ml_explanation") or {}
        if xai.get("token_weights"):
            lines.append(f"XAI ({xai.get('method', 'LIME')}): {xai.get('summary', '')}")
            f_tokens = [f"{t['word']} (+{t['impact_percent']}%)" for t in xai["token_weights"] if t["polarity"] == "fake"]
            r_tokens = [f"{t['word']} (-{t['impact_percent']}%)" for t in xai["token_weights"] if t["polarity"] == "real"]
            if f_tokens:
                lines.append(f"   - Fake Drivers: {', '.join(f_tokens[:4])}")
            if r_tokens:
                lines.append(f"   - Real Drivers: {', '.join(r_tokens[:4])}")
    else:
        lines.append("ML MODEL:    (not loaded -- run 'train' first for ML scoring)")
    rb = result["rule_based"]
    lines.append(f"RULE SCORE:  {rb['suspicion_score']}/100")
    if rb["flags"]:
        lines.append("RED FLAGS:")
        for flag in rb["flags"]:
            lines.append(f"   - {flag}")
    else:
        lines.append("RED FLAGS:   none detected")
    lines.append("=" * 70)
    lines.append(
        "NOTE: This is an automated estimate, not a fact-check. Always verify "
        "important claims with trusted primary sources."
    )
    return "\n".join(lines)


def cmd_train(args):
    true_path = Path(args.true) if getattr(args, "true", None) else None
    fake_path = Path(args.fake) if getattr(args, "fake", None) else None
    data_path = Path(args.data) if getattr(args, "data", None) else None

    if not data_path and not (true_path and fake_path):
        if TRUE_DATA_PATH.exists() and FAKE_DATA_PATH.exists():
            true_path = TRUE_DATA_PATH
            fake_path = FAKE_DATA_PATH
        else:
            ensure_sample_dataset_file()
            data_path = SAMPLE_DATA_PATH

    detector = FakeNewsDetector()
    if true_path and fake_path:
        print(f"Training on Real ({true_path}) & Fake ({fake_path}) datasets...")
        metrics = detector.train(true_path=true_path, fake_path=fake_path)
    elif data_path and data_path.exists():
        print(f"Training on: {data_path}")
        metrics = detector.train(csv_path=data_path)
    else:
        sys.exit(f"Data file not found: {data_path}")

    detector.save()

    print(f"\nTrained on {metrics['n_train']} examples, held out {metrics['n_test']}.")
    print(f"Hold-out accuracy: {metrics['accuracy']*100:.2f}%\n")
    print(metrics["report"])
    print(f"Model saved to: {MODEL_PATH}")


def load_detector_or_exit():
    detector = FakeNewsDetector()
    if MODEL_PATH.exists():
        detector.load()
    else:
        print("[warn] No trained model found at fake_news_model.pkl.")
        print("       Running using rule-based heuristics only.")
        print("       To enable ML: python3 fake_news_detector.py train\n")
    return detector


def cmd_predict(args):
    if args.file:
        p = Path(args.file)
        if not p.exists():
            sys.exit(f"File not found: {p}")
        text = p.read_text(encoding="utf-8", errors="ignore")
    elif args.text:
        text = args.text
    else:
        sys.exit("Provide either --text '...' or --file path/to/article.txt")

    detector = load_detector_or_exit()
    result = detector.analyze(text)
    print(format_report(text, result))


def cmd_interactive(args):
    detector = load_detector_or_exit()
    print("=" * 70)
    print("FactGuard Interactive Mode")
    print("Paste or type a claim / article, then press Enter.")
    print("Type 'exit' or press Ctrl+C to quit.")
    print("=" * 70)

    while True:
        try:
            text = input("\nClaim > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break
        if not text:
            continue
        if text.lower() in ("exit", "quit", "q"):
            print("Bye!")
            break
        res = detector.analyze(text)
        print(format_report(text, res))


def main():
    parser = argparse.ArgumentParser(description="FactGuard AI Fake News Detector")
    subparsers = parser.add_subparsers(dest="command")

    p_train = subparsers.add_parser("train", help="Train TF-IDF + Logistic Regression model")
    p_train.add_argument("--data", help="Path to training CSV (columns: text, label)")
    p_train.add_argument("--true", help="Path to True.csv news dataset")
    p_train.add_argument("--fake", help="Path to Fake.csv news dataset")
    p_train.set_defaults(func=cmd_train)

    p_predict = subparsers.add_parser("predict", help="Predict on text or file")
    p_predict.add_argument("--text", help="Text to classify")
    p_predict.add_argument("--file", help="Path to text file")
    p_predict.set_defaults(func=cmd_predict)

    p_inter = subparsers.add_parser("interactive", help="Interactive terminal mode")
    p_inter.set_defaults(func=cmd_interactive)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)
    args.func(args)


if __name__ == "__main__":
    main()
