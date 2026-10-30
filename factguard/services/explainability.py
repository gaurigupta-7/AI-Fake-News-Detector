"""FactGuard Explainable AI (XAI) Service.

Implements Local Interpretable Model-Agnostic Explanations (LIME) and local feature
attribution for transparent fake news classification, inspired by Hashmi et al. (IEEE Access 2024).
"""

import re
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    from lime.lime_text import LimeTextExplainer
    LIME_AVAILABLE = True
except ImportError:
    LIME_AVAILABLE = False


class XAIExplainer:
    """Provides local model-agnostic explanations (LIME) and token-level attribution."""

    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self._explainer: Optional[Any] = None
        if LIME_AVAILABLE:
            try:
                self._explainer = LimeTextExplainer(
                    class_names=["REAL", "FAKE"],
                    split_expression=r"\W+",
                    random_state=self.random_state,
                    bow=True,
                )
            except Exception:
                self._explainer = None

    def is_lime_available(self) -> bool:
        """Checks if LIME backend is initialized."""
        return self._explainer is not None

    def explain(
        self,
        text: str,
        predict_proba_fn: Callable[[List[str]], Any],
        top_labels: int = 2,
        num_features: int = 8,
        num_samples: int = 350,
    ) -> Dict[str, Any]:
        """Generates local feature explanations using LIME with deterministic fallback.

        Args:
            text: Input news article or claim.
            predict_proba_fn: Function accepting a list of texts and returning (N, 2) probabilities.
            top_labels: Number of target classes to score.
            num_features: Number of influential words/tokens to extract.
            num_samples: Number of perturbed samples for LIME local surrogate fitting.

        Returns:
            Dictionary containing method, token_weights, fake_signals, real_signals, and summary.
        """
        if not text or not text.strip():
            return self._empty_result("Empty text input.")

        cleaned = text.strip()
        words = re.findall(r"\b[a-zA-Z]{3,}\b", cleaned)
        if len(words) < 2:
            return self._empty_result("Text too short for statistical LIME perturbation.")

        # Attempt LIME explanation
        if self._explainer is not None:
            try:
                exp = self._explainer.explain_instance(
                    text_instance=cleaned,
                    classifier_fn=predict_proba_fn,
                    labels=[1],  # Label 1 = FAKE
                    num_features=num_features,
                    num_samples=min(num_samples, max(80, len(words) * 15)),
                )
                feature_weights: List[Tuple[str, float]] = exp.as_list(label=1)
                return self._format_explanation(feature_weights, method="LIME (Local Interpretable Model-Agnostic Explanations)")
            except Exception:
                # If LIME raises on edge-case text, fallback gracefully to leave-one-out perturbation
                pass

        # Robust surrogate fallback: Local Leave-One-Out (LOO) token ablation
        return self._fallback_perturbation_explain(cleaned, predict_proba_fn, num_features)

    def _fallback_perturbation_explain(
        self,
        text: str,
        predict_proba_fn: Callable[[List[str]], Any],
        num_features: int,
    ) -> Dict[str, Any]:
        """Ablation-based local attribution if LIME sampler encounters an edge case."""
        words = list(dict.fromkeys(re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())))
        if not words:
            return self._empty_result("No significant tokens found.")

        try:
            base_prob = predict_proba_fn([text])[0][1]  # P(Fake)
        except Exception:
            return self._empty_result("Classifier inference error during perturbation.")

        sample_words = words[:25]  # Evaluate up to 25 unique tokens for speed
        ablated_texts = []
        for w in sample_words:
            ablated = re.sub(rf"\b{re.escape(w)}\b", " ", text, flags=re.IGNORECASE)
            ablated_texts.append(ablated)

        try:
            ablated_probs = predict_proba_fn(ablated_texts)
            contributions = []
            for w, ab_prob in zip(sample_words, ablated_probs):
                # If removing w lowers P(Fake), w was pushing toward FAKE (positive impact)
                diff = float(base_prob - ab_prob[1])
                if abs(diff) > 0.005:
                    contributions.append((w, diff * 3.5))

            contributions.sort(key=lambda x: abs(x[1]), reverse=True)
            return self._format_explanation(
                contributions[:num_features],
                method="Local Perturbation Feature Attribution",
            )
        except Exception:
            return self._empty_result("Perturbation evaluation failed.")

    def _format_explanation(
        self,
        feature_weights: List[Tuple[str, float]],
        method: str,
    ) -> Dict[str, Any]:
        """Standardizes token weights and generates narrative explanation."""
        fake_signals = []
        real_signals = []
        token_weights = []

        for term, weight in feature_weights:
            clean_term = term.strip().lower()
            w_float = round(float(weight), 4)
            polarity = "fake" if w_float > 0 else "real"
            impact_percent = round(abs(w_float) * 100, 1)

            token_weights.append({
                "word": clean_term,
                "weight": w_float,
                "polarity": polarity,
                "impact_percent": impact_percent,
            })

            if w_float > 0.01:
                fake_signals.append({"word": clean_term, "weight": w_float})
            elif w_float < -0.01:
                real_signals.append({"word": clean_term, "weight": abs(w_float)})

        # Sort signals by highest impact
        fake_signals.sort(key=lambda x: x["weight"], reverse=True)
        real_signals.sort(key=lambda x: x["weight"], reverse=True)

        # Build narrative summary
        if fake_signals and not real_signals:
            top_f = ", ".join(f"'{x['word']}'" for x in fake_signals[:3])
            summary = f"LIME local interpretability identified {top_f} as primary drivers of misinformation probability."
        elif real_signals and not fake_signals:
            top_r = ", ".join(f"'{x['word']}'" for x in real_signals[:3])
            summary = f"LIME local interpretability identified {top_r} as characteristic of credible news reporting."
        elif fake_signals and real_signals:
            summary = (
                f"LIME identified conflicting signals: '{fake_signals[0]['word']}' increased fake likelihood, "
                f"while '{real_signals[0]['word']}' supported authentic journalistic phrasing."
            )
        else:
            summary = "Tokens displayed neutral sentiment with no dominant misinformation markers."

        return {
            "method": method,
            "summary": summary,
            "token_weights": token_weights,
            "fake_signals": [x["word"] for x in fake_signals],
            "real_signals": [x["word"] for x in real_signals],
            "detailed_signals": {
                "fake": fake_signals,
                "real": real_signals,
            },
        }

    def _empty_result(self, reason: str) -> Dict[str, Any]:
        return {
            "method": "None",
            "summary": reason,
            "token_weights": [],
            "fake_signals": [],
            "real_signals": [],
            "detailed_signals": {"fake": [], "real": []},
        }
