"""FactGuard Fresh Random Internet Dataset Evaluation Script.

Evaluates the trained multi-source model and hybrid detector against a newly created,
completely unseen dataset of 24 articles sourced randomly from 2024 internet news and fact checks.
"""

import csv
import sys
from pathlib import Path

# Add project root to path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from config import MODEL_PATH
from factguard.services.detector import DetectorService
from factguard.services.heuristics import HeuristicsEngine
from factguard.services.lexicons import LexiconStore
from factguard.services.ml_pipeline import MLPipeline


def main():
    dataset_path = ROOT_DIR / "data" / "fresh_random_internet_test.csv"
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found at {dataset_path}")

    pipeline = MLPipeline(MODEL_PATH)
    if not pipeline.load(MODEL_PATH):
        raise RuntimeError(f"Could not load model at {MODEL_PATH}")

    heuristics = HeuristicsEngine(LexiconStore())
    detector = DetectorService(pipeline, heuristics)

    samples = []
    with open(dataset_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            samples.append({
                "id": int(row["id"]),
                "title": row["title"],
                "text": row["text"],
                "category": row["category"],
                "label": int(row["label"]),
                "source": row["source_reference"],
            })

    n_real = sum(1 for s in samples if s["label"] == 0)
    n_fake = sum(1 for s in samples if s["label"] == 1)

    print("=" * 75)
    print("FACTGUARD EVALUATION: FRESH RANDOM INTERNET DATASET (2024)")
    print("=" * 75)
    print(f"Total Evaluated Samples: {len(samples)} (Real: {n_real}, Fake: {n_fake})")

    y_true = []
    y_pred_comb = []
    y_pred_ml = []
    p_fakes = []
    audit = []

    for s in samples:
        full_text = f"{s['title']}. {s['text']}"
        res = detector.analyze(full_text)

        p_fake = res["ml_prediction"]["p_fake"]
        p_fakes.append(p_fake)
        pred_ml = 1 if p_fake >= 0.50 else 0
        pred_comb = 0 if res["verdict"] == "REAL" else 1

        y_true.append(s["label"])
        y_pred_comb.append(pred_comb)
        y_pred_ml.append(pred_ml)

        passed = (s["label"] == 1 and res["verdict"] in ("FAKE", "UNVERIFIED")) or (
            s["label"] == 0 and res["verdict"] == "REAL"
        )

        audit.append({
            "id": s["id"],
            "title": s["title"],
            "category": s["category"],
            "truth": "FAKE" if s["label"] == 1 else "REAL",
            "verdict": res["verdict"],
            "score": res["score"],
            "p_fake": round(p_fake * 100, 1),
            "passed": passed,
            "flags": res["red_flags"],
            "lime_fake": res["ml_explanation"].get("fake_signals", []),
            "lime_real": res["ml_explanation"].get("real_signals", []),
        })

    acc = accuracy_score(y_true, y_pred_comb)
    prec = precision_score(y_true, y_pred_comb)
    rec = recall_score(y_true, y_pred_comb)
    f1 = f1_score(y_true, y_pred_comb)
    auc = roc_auc_score(y_true, p_fakes)
    cm = confusion_matrix(y_true, y_pred_comb)

    print("\n" + "=" * 50)
    print("1. OVERALL COMBINED SYSTEM (ML + HEURISTICS)")
    print("=" * 50)
    print(f"Accuracy:          {acc * 100:.2f}% ({sum(1 for a in audit if a['passed'])}/{len(samples)} correct)")
    print(f"Precision (Fake):  {prec * 100:.2f}%")
    print(f"Recall (Fake):     {rec * 100:.2f}%")
    print(f"F1-Score (Fake):   {f1 * 100:.2f}%")
    print(f"ROC-AUC Score:     {auc * 100:.2f}%")

    print("\nConfusion Matrix:")
    print("                  Predicted Real    Predicted Untrusted (Fake/Unverified)")
    print(f"Actual Real (0):  {cm[0, 0]:<17} {cm[0, 1]:<15}")
    print(f"Actual Fake (1):  {cm[1, 0]:<17} {cm[1, 1]:<15}")

    print("\n" + "=" * 50)
    print("2. STANDALONE ML MODEL")
    print("=" * 50)
    acc_ml = accuracy_score(y_true, y_pred_ml)
    prec_ml = precision_score(y_true, y_pred_ml)
    rec_ml = recall_score(y_true, y_pred_ml)
    f1_ml = f1_score(y_true, y_pred_ml)
    print(f"ML Accuracy:       {acc_ml * 100:.2f}%")
    print(f"ML Precision:      {prec_ml * 100:.2f}%")
    print(f"ML Recall:         {rec_ml * 100:.2f}%")
    print(f"ML F1-Score:       {f1_ml * 100:.2f}%")

    print("\n" + "=" * 50)
    print("3. CATEGORY-WISE BREAKDOWN")
    print("=" * 50)
    categories = sorted(list(set(s["category"] for s in samples)))
    for cat in categories:
        cat_samples = [a for a in audit if a["category"] == cat]
        cat_correct = sum(1 for a in cat_samples if a["passed"])
        print(f"  * {cat:<15}: {cat_correct}/{len(cat_samples)} correct ({cat_correct/len(cat_samples)*100:.1f}%)")

    print("\n" + "=" * 50)
    print("4. COMPLETE ARTICLE-BY-ARTICLE AUDIT")
    print("=" * 50)
    for a in audit:
        status = "PASSED" if a["passed"] else "FAILED"
        print(f"[{status}] #{a['id']:02d} [{a['category']}] Ground Truth: {a['truth']} -> Verdict: {a['verdict']} (Credibility: {a['score']}/100, P(Fake): {a['p_fake']}%)")
        print(f"   Headline: {a['title']}")
        if a["lime_fake"]:
            print(f"   LIME Fake Signals: {', '.join(a['lime_fake'][:4])}")
        if a["lime_real"]:
            print(f"   LIME Real Signals: {', '.join(a['lime_real'][:4])}")
        if a["flags"]:
            print(f"   Flags: {', '.join(a['flags'][:2])}")
        print("-" * 75)


if __name__ == "__main__":
    main()
