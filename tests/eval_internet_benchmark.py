"""FactGuard Internet Benchmark Evaluation Script.

Evaluates the trained model and hybrid detector against a newly created,
unseen dataset sourced from real-world 2024 news events and verified fact-checks.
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


def run_benchmark():
    dataset_path = Path("data/internet_benchmark_dataset.csv")
    if not dataset_path.exists():
        raise FileNotFoundError(f"Benchmark file not found at {dataset_path}")

    pipeline = MLPipeline(MODEL_PATH)
    if not pipeline.load(MODEL_PATH):
        raise RuntimeError("Failed to load fake_news_model.pkl")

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
    print("=" * 70)
    print("FACTGUARD EVALUATION ON INTERNET FACT-CHECK BENCHMARK (2024)")
    print("=" * 70)
    print(f"Total Test Articles: {len(samples)} (Real: {n_real}, Fake/Hoaxes: {n_fake})")

    y_true = []
    y_pred_ml = []
    y_pred_combined = []
    p_fake_scores = []
    audit = []

    for s in samples:
        full_text = f"{s['title']}. {s['text']}"
        res = detector.analyze(full_text)

        p_fake = res["ml_prediction"]["p_fake"]
        p_fake_scores.append(p_fake)
        pred_ml = 1 if p_fake >= 0.50 else 0
        pred_comb = 1 if res["confidence_percent"] >= 50.0 else 0

        y_true.append(s["label"])
        y_pred_ml.append(pred_ml)
        y_pred_combined.append(pred_comb)

        audit.append({
            "id": s["id"],
            "title": s["title"],
            "category": s["category"],
            "ground_truth": "FAKE" if s["label"] == 1 else "REAL",
            "pred_ml": "FAKE" if pred_ml == 1 else "REAL",
            "pred_comb": "FAKE" if pred_comb == 1 else "REAL",
            "score": res["score"],
            "p_fake": round(p_fake * 100, 1),
            "verdict": res["verdict"],
            "flags": res["red_flags"],
            "lime_fake": res["ml_explanation"].get("fake_signals", []),
            "lime_real": res["ml_explanation"].get("real_signals", []),
        })

    # Combined System Metrics
    acc_comb = accuracy_score(y_true, y_pred_combined)
    prec_comb = precision_score(y_true, y_pred_combined)
    rec_comb = recall_score(y_true, y_pred_combined)
    f1_comb = f1_score(y_true, y_pred_combined)
    cm_comb = confusion_matrix(y_true, y_pred_combined)
    auc_score = roc_auc_score(y_true, p_fake_scores)

    # Standalone ML Metrics
    acc_ml = accuracy_score(y_true, y_pred_ml)
    prec_ml = precision_score(y_true, y_pred_ml)
    rec_ml = recall_score(y_true, y_pred_ml)
    f1_ml = f1_score(y_true, y_pred_ml)
    cm_ml = confusion_matrix(y_true, y_pred_ml)

    print("\n" + "=" * 50)
    print("1. OVERALL COMBINED SYSTEM (ML + HEURISTICS)")
    print("=" * 50)
    print(f"Accuracy:          {acc_comb * 100:.2f}%")
    print(f"Precision (Fake):  {prec_comb * 100:.2f}%")
    print(f"Recall (Fake):     {rec_comb * 100:.2f}%")
    print(f"F1-Score (Fake):   {f1_comb * 100:.2f}%")
    print(f"ROC-AUC Score:     {auc_score * 100:.2f}%")

    print("\nConfusion Matrix (Combined System):")
    print("                  Predicted Real    Predicted Fake")
    print(f"Actual Real (0):  {cm_comb[0, 0]:<17} {cm_comb[0, 1]:<15}")
    print(f"Actual Fake (1):  {cm_comb[1, 0]:<17} {cm_comb[1, 1]:<15}")

    print("\n" + "=" * 50)
    print("2. STANDALONE SUBWORD ML MODEL")
    print("=" * 50)
    print(f"Accuracy:          {acc_ml * 100:.2f}%")
    print(f"Precision (Fake):  {prec_ml * 100:.2f}%")
    print(f"Recall (Fake):     {rec_ml * 100:.2f}%")
    print(f"F1-Score (Fake):   {f1_ml * 100:.2f}%")

    print("\nConfusion Matrix (Standalone ML):")
    print("                  Predicted Real    Predicted Fake")
    print(f"Actual Real (0):  {cm_ml[0, 0]:<17} {cm_ml[0, 1]:<15}")
    print(f"Actual Fake (1):  {cm_ml[1, 0]:<17} {cm_ml[1, 1]:<15}")

    # Category breakdown
    print("\n" + "=" * 50)
    print("3. CATEGORY-WISE ACCURACY BREAKDOWN")
    print("=" * 50)
    categories = sorted(list(set(s["category"] for s in samples)))
    for cat in categories:
        cat_samples = [a for a in audit if a["category"] == cat]
        cat_correct = sum(1 for a in cat_samples if a["ground_truth"] == a["pred_comb"])
        print(f"  * {cat:<15}: {cat_correct}/{len(cat_samples)} correct ({cat_correct/len(cat_samples)*100:.1f}%)")

    # Full Audit Report
    print("\n" + "=" * 50)
    print("4. COMPLETE ARTICLE-BY-ARTICLE AUDIT")
    print("=" * 50)
    for a in audit:
        status = "PASSED" if a["ground_truth"] == a["pred_comb"] else "FAILED"
        print(f"[{status}] #{a['id']:02d} [{a['category']}] Ground Truth: {a['ground_truth']} | System: {a['pred_comb']} (Credibility: {a['score']}/100, P(Fake): {a['p_fake']}%)")
        print(f"   Headline: {a['title']}")
        if a["lime_fake"]:
            print(f"   LIME Fake Signals: {', '.join(a['lime_fake'][:4])}")
        if a["lime_real"]:
            print(f"   LIME Real Signals: {', '.join(a['lime_real'][:4])}")
        print("-" * 70)


if __name__ == "__main__":
    run_benchmark()
