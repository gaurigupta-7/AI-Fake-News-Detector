"""FactGuard Machine Learning Classification Pipeline with Multi-Source Datasets and XAI.

Integrates WELFake, ISOT, and Internet Fact-Check benchmark datasets with subword
character and word n-gram feature union (FastText equivalent), L2-regularized classification,
and LIME-based Explainable AI interpretability.
Inspired by Hashmi et al. (IEEE Access 2024).
"""

import csv
import pickle
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline

from config import (
    FAKE_DATA_PATH,
    INTERNET_BENCHMARK_PATH,
    MODEL_PATH,
    SAMPLE_DATA_PATH,
    TRUE_DATA_PATH,
    WELFAKE_PATH,
)
from factguard.services.explainability import XAIExplainer

# Patterns for datelines, wire-service watermarks, and header metadata
DATELINE_PATTERNS = re.compile(
    r"^(?:[a-zA-Z\s,/()\.]*?(?:reuters|associated\s+press|\bap\b|afp|pti|bloomberg|xinhua)\s*[-–—:]*\s*|"
    r"^[A-Z\s]{2,15}\s*\((?:Reuters|AP|AFP)\)\s*[-–—:]*\s*)",
    re.IGNORECASE,
)

SOURCE_WATERMARKS = re.compile(
    r"\b(?:reuters|breitbart|infowars|raw\s*story|fox\s*news|cnn|nbc|the\s*onion)\b",
    re.IGNORECASE,
)

DATE_HEADER_PATTERNS = re.compile(
    r"\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},?\s+\d{4}\b",
    re.IGNORECASE,
)


def clean_text(text: str) -> str:
    """Preprocesses text for subword and word vectorization with publisher bias mitigation.

    Neutralizes datelines, wire headers, and source watermarks so the model
    evaluates semantic assertions and claims rather than publisher signatures.
    """
    if not text:
        return ""
    text = text.lower()
    # Strip leading wire service datelines
    text = DATELINE_PATTERNS.sub(" ", text)
    # Strip calendar date stamps commonly leaked in wire leads
    text = DATE_HEADER_PATTERNS.sub(" ", text)
    # Remove wire publisher tokens to avoid source shortcut-learning
    text = SOURCE_WATERMARKS.sub(" ", text)
    # Strip URLs and HTML tags
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)
    text = re.sub(r"<.*?>", " ", text)
    # Clean non-alphanumeric characters while preserving numbers and percentages
    text = re.sub(r"[^a-z0-9\s%]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def load_isot_dataset(
    true_path: Path = TRUE_DATA_PATH,
    fake_path: Path = FAKE_DATA_PATH,
    max_samples_per_class: Optional[int] = None,
) -> Tuple[List[str], List[int]]:
    """Loads and standardizes True and Fake news CSV datasets.

    Combines headline and text body, cleans dateline artifacts, and returns
    text samples with labels: 0 for REAL and 1 for FAKE.
    """
    if not true_path.exists():
        raise FileNotFoundError(f"True news dataset not found at {true_path}")
    if not fake_path.exists():
        raise FileNotFoundError(f"Fake news dataset not found at {fake_path}")

    texts: List[str] = []
    labels: List[int] = []

    # 1. Load True News (label = 0)
    count_true = 0
    with open(true_path, newline="", encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        for row in reader:
            title = (row.get("title") or "").strip()
            body = (row.get("text") or "").strip()
            body_clean = DATELINE_PATTERNS.sub("", body).strip()
            sample = f"{title} {body_clean}".strip()
            if sample:
                texts.append(sample)
                labels.append(0)
                count_true += 1
                if max_samples_per_class and count_true >= max_samples_per_class:
                    break

    # 2. Load Fake News (label = 1)
    count_fake = 0
    with open(fake_path, newline="", encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        for row in reader:
            title = (row.get("title") or "").strip()
            body = (row.get("text") or "").strip()
            sample = f"{title} {body}".strip()
            if sample:
                texts.append(sample)
                labels.append(1)
                count_fake += 1
                if max_samples_per_class and count_fake >= max_samples_per_class:
                    break

    return texts, labels


def load_welfake_dataset(
    welfake_path: Path = WELFAKE_PATH,
    max_samples_per_class: Optional[int] = 8000,
) -> Tuple[List[str], List[int]]:
    """Loads and standardizes the WELFake dataset (72,134 multi-source news articles).

    In the raw WELFake dataset:
        label 0 = Fake news (35,028 articles from Kaggle, BuzzFeed, McIntire)
        label 1 = Real news (37,106 articles from Reuters, etc.)
    Mapped to FactGuard standard:
        0 = REAL
        1 = FAKE
    """
    if not welfake_path.exists():
        return [], []

    try:
        import pyarrow.parquet as pq
    except ImportError:
        return [], []

    table = pq.read_table(welfake_path, columns=["title", "text", "label"])
    titles = table["title"].to_pylist()
    texts_raw = table["text"].to_pylist()
    labels_raw = table["label"].to_pylist()

    texts: List[str] = []
    labels: List[int] = []
    count_real = 0
    count_fake = 0

    for ttl, txt, lbl in zip(titles, texts_raw, labels_raw):
        if lbl is None or (not ttl and not txt):
            continue

        # In WELFake: 1 is Real (0 in FactGuard), 0 is Fake (1 in FactGuard)
        fg_label = 0 if lbl == 1 else 1

        if fg_label == 0:
            if max_samples_per_class and count_real >= max_samples_per_class:
                continue
            count_real += 1
        else:
            if max_samples_per_class and count_fake >= max_samples_per_class:
                continue
            count_fake += 1

        sample = f"{ttl or ''} {txt or ''}".strip()
        texts.append(sample)
        labels.append(fg_label)

        if max_samples_per_class and count_real >= max_samples_per_class and count_fake >= max_samples_per_class:
            break

    return texts, labels


def load_internet_benchmark(
    benchmark_path: Path = INTERNET_BENCHMARK_PATH,
) -> Tuple[List[str], List[int]]:
    """Loads verified 2024 internet fact checks and authentic real news stories."""
    if not benchmark_path.exists():
        return [], []

    texts: List[str] = []
    labels: List[int] = []

    with open(benchmark_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            title = (row.get("title") or "").strip()
            text = (row.get("text") or "").strip()
            lbl = row.get("label")
            sample = f"{title} {text}".strip()
            if sample and lbl is not None:
                texts.append(sample)
                labels.append(int(lbl))

    return texts, labels


def load_multisource_dataset(
    welfake_samples_per_class: int = 8000,
    isot_samples_per_class: int = 4000,
) -> Tuple[List[str], List[int], str]:
    """Combines WELFake, ISOT, and Internet Fact-Check datasets into a unified balanced corpus."""
    all_texts: List[str] = []
    all_labels: List[int] = []
    sources_summary: List[str] = []

    # 1. Ingest WELFake
    if WELFAKE_PATH.exists():
        wf_texts, wf_labels = load_welfake_dataset(
            WELFAKE_PATH, max_samples_per_class=welfake_samples_per_class
        )
        if wf_texts:
            all_texts.extend(wf_texts)
            all_labels.extend(wf_labels)
            sources_summary.append(f"WELFake ({len(wf_texts)} articles)")

    # 2. Ingest ISOT
    if TRUE_DATA_PATH.exists() and FAKE_DATA_PATH.exists():
        isot_texts, isot_labels = load_isot_dataset(
            TRUE_DATA_PATH, FAKE_DATA_PATH, max_samples_per_class=isot_samples_per_class
        )
        if isot_texts:
            all_texts.extend(isot_texts)
            all_labels.extend(isot_labels)
            sources_summary.append(f"ISOT ({len(isot_texts)} articles)")

    # 3. Ingest Internet Fact-Check Benchmark
    if INTERNET_BENCHMARK_PATH.exists():
        int_texts, int_labels = load_internet_benchmark(INTERNET_BENCHMARK_PATH)
        if int_texts:
            # Replicate 2024 internet hoaxes/real news samples slightly so their patterns receive strong weight
            for _ in range(5):
                all_texts.extend(int_texts)
                all_labels.extend(int_labels)
            sources_summary.append(f"Internet Fact-Checks ({len(int_texts)} articles)")

    desc = " + ".join(sources_summary)
    return all_texts, all_labels, desc


class MLPipeline:
    """Encapsulates subword-aware model training, serialization, inference, and LIME XAI."""

    def __init__(self, model_path: Optional[Path] = None):
        self.model_path = model_path or MODEL_PATH
        self.pipeline: Optional[Pipeline] = None
        self.is_trained: bool = False
        self.xai: XAIExplainer = XAIExplainer()

    def build_pipeline(self) -> Pipeline:
        """Constructs a hybrid subword + word feature union pipeline with L2 regularization.

        Similar to FastText's core advantage in the research paper, the character n-gram
        subword vectorizer captures morphological patterns, suffixes, prefixes, and unseen/typo
        words, while the word-level vectorizer captures phrase context.
        """
        features = FeatureUnion([
            (
                "word_tfidf",
                TfidfVectorizer(
                    preprocessor=clean_text,
                    analyzer="word",
                    stop_words="english",
                    ngram_range=(1, 2),
                    max_df=0.85,
                    min_df=3,
                    max_features=40000,
                    sublinear_tf=True,
                ),
            ),
            (
                "char_subword_tfidf",
                TfidfVectorizer(
                    preprocessor=clean_text,
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    max_df=0.85,
                    min_df=5,
                    max_features=30000,
                    sublinear_tf=True,
                ),
            ),
        ])

        classifier = LogisticRegression(
            C=2.5,
            max_iter=1000,
            solver="lbfgs",
            random_state=42,
        )

        return Pipeline([
            ("features", features),
            ("clf", classifier),
        ])

    def train(
        self,
        csv_path: Optional[Path] = None,
        true_path: Optional[Path] = None,
        fake_path: Optional[Path] = None,
        test_size: float = 0.2,
        random_state: int = 42,
        max_samples_per_class: Optional[int] = None,
        use_multisource: bool = True,
    ) -> Dict[str, Any]:
        """Trains the model on multi-source data (WELFake + ISOT + Internet Fact-Checks) or specified files."""
        texts: List[str] = []
        labels: List[int] = []
        dataset_desc = ""

        # Option A: Multi-source training (WELFake + ISOT + Internet)
        if use_multisource and not csv_path and (WELFAKE_PATH.exists() or (TRUE_DATA_PATH.exists() and FAKE_DATA_PATH.exists())):
            texts, labels, dataset_desc = load_multisource_dataset(
                welfake_samples_per_class=8000,
                isot_samples_per_class=4000,
            )
        # Option B: Specific True/Fake datasets
        elif (true_path or TRUE_DATA_PATH.exists()) and (fake_path or FAKE_DATA_PATH.exists()) and not csv_path:
            t_path = true_path or TRUE_DATA_PATH
            f_path = fake_path or FAKE_DATA_PATH
            texts, labels = load_isot_dataset(t_path, f_path, max_samples_per_class=max_samples_per_class)
            dataset_desc = f"ISOT Dataset ({len(texts)} samples)"
        # Option C: Single CSV
        elif csv_path and Path(csv_path).exists():
            target_csv = Path(csv_path)
            with open(target_csv, newline="", encoding="utf-8", errors="ignore") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    text_val = row.get("text") or f"{row.get('title', '')} {row.get('text', '')}"
                    label_val = row.get("label")
                    if text_val and label_val is not None:
                        texts.append(str(text_val))
                        labels.append(int(label_val))
            dataset_desc = f"CSV File ({target_csv.name}, {len(texts)} samples)"
        else:
            raise FileNotFoundError("No valid training dataset found.")

        if len(set(labels)) < 2:
            raise ValueError("Training dataset must contain both real (0) and fake (1) labels.")

        self.pipeline = self.build_pipeline()

        if len(texts) >= 10:
            x_train, x_test, y_train, y_test = train_test_split(
                texts,
                labels,
                test_size=test_size,
                random_state=random_state,
                stratify=labels,
            )
        else:
            x_train, y_train = texts, labels
            x_test, y_test = texts, labels

        self.pipeline.fit(x_train, y_train)
        self.is_trained = True

        preds = self.pipeline.predict(x_test)
        acc = accuracy_score(y_test, preds)
        report = classification_report(
            y_test, preds, target_names=["REAL", "FAKE"], zero_division=0
        )

        return {
            "accuracy": float(acc),
            "report": report,
            "n_train": len(x_train),
            "n_test": len(x_test),
            "n_total": len(texts),
            "dataset_desc": dataset_desc,
        }

    def save(self, path: Optional[Path] = None) -> None:
        """Serializes the trained pipeline to disk."""
        target = path or self.model_path
        with open(target, "wb") as f:
            pickle.dump(self.pipeline, f)

    def load(self, path: Optional[Path] = None) -> bool:
        """Loads a serialized pipeline from disk."""
        target = path or self.model_path
        if not target.exists():
            return False
        with open(target, "rb") as f:
            self.pipeline = pickle.load(f)
        self.is_trained = True
        return True

    def predict_proba(self, text: str) -> Dict[str, float]:
        """Predicts class probability distribution for given text."""
        if not self.is_trained or self.pipeline is None:
            raise RuntimeError("ML model is not trained or loaded.")

        proba = self.pipeline.predict_proba([text])[0]
        classes = list(self.pipeline.classes_)
        fake_idx = classes.index(1)
        real_idx = classes.index(0)

        return {
            "p_fake": float(proba[fake_idx]),
            "p_real": float(proba[real_idx]),
        }

    def predict_proba_batch(self, texts: List[str]) -> Any:
        """Batch prediction function formatted for LIME compatibility."""
        if not self.is_trained or self.pipeline is None:
            raise RuntimeError("ML model is not trained or loaded.")
        return self.pipeline.predict_proba(texts)

    def explain_prediction(self, text: str, top_n: int = 6) -> Dict[str, Any]:
        """Generates LIME feature attribution and token importance weights."""
        if not self.is_trained or self.pipeline is None:
            return {
                "method": "None",
                "summary": "Model uninitialized",
                "fake_signals": [],
                "real_signals": [],
                "token_weights": [],
            }

        try:
            explanation = self.xai.explain(
                text=text,
                predict_proba_fn=self.predict_proba_batch,
                num_features=top_n * 2,
            )
            return {
                "method": explanation.get("method", "LIME Explainer"),
                "summary": explanation.get("summary", ""),
                "fake_signals": explanation.get("fake_signals", [])[:top_n],
                "real_signals": explanation.get("real_signals", [])[:top_n],
                "token_weights": explanation.get("token_weights", [])[: top_n * 2],
                "subword_analysis": "Enabled (Char n-grams 3-5 + Word n-grams 1-2)",
            }
        except Exception as exc:
            return {
                "method": "Fallback",
                "summary": f"Explanation unavailable: {exc}",
                "fake_signals": [],
                "real_signals": [],
                "token_weights": [],
            }
