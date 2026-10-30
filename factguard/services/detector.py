"""FactGuard Core Detector Service.

Orchestrates heuristic rule evaluation and machine learning prediction into a unified credibility score.
"""

from typing import Dict, List, Optional

from config import (
    FALLBACK_SOURCES,
    HEURISTIC_WEIGHT,
    ML_WEIGHT,
    VERDICT_MAP,
)
from factguard.services.heuristics import HeuristicsEngine
from factguard.services.ml_pipeline import MLPipeline


class DetectorService:
    """Combines rule-based heuristics and ML classifiers into a single assessment."""

    def __init__(
        self,
        ml_pipeline: Optional[MLPipeline] = None,
        heuristics: Optional[HeuristicsEngine] = None,
        ml_weight: float = ML_WEIGHT,
        heuristic_weight: float = HEURISTIC_WEIGHT,
    ):
        self.ml_pipeline = ml_pipeline or MLPipeline()
        self.heuristics = heuristics or HeuristicsEngine()
        self.ml_weight = ml_weight
        self.heuristic_weight = heuristic_weight

    def analyze(self, text: str) -> Dict[str, any]:
        """Analyzes text and returns combined confidence, verdict, and breakdown."""
        if not text or not text.strip():
            raise ValueError("Input text cannot be empty.")

        rules = self.heuristics.analyze(text)

        ml_pred = None
        ml_explanation = {"fake_signals": [], "real_signals": []}
        ml_component = 0.5  # neutral fallback if model is uninitialized
        if self.ml_pipeline.is_trained:
            try:
                ml_pred = self.ml_pipeline.predict_proba(text)
                ml_component = ml_pred["p_fake"]
                ml_explanation = self.ml_pipeline.explain_prediction(text)
            except Exception:
                ml_component = 0.5

        rule_component = rules["suspicion_score"] / 100.0
        flags_count = len(rules.get("flags", []))

        # Compounding Probabilistic Fusion:
        # Heuristic rules accumulate suspicion with ML probability rather than averaging it down.
        if rule_component > 0:
            combined = ml_component + (1.0 - ml_component) * (rule_component * 0.75)
        else:
            combined = ml_component

        # Escalate fakeness when multiple strong red flags are triggered
        if flags_count >= 3:
            combined = max(combined, 0.72)
        elif flags_count >= 2:
            combined = max(combined, 0.58)
        elif flags_count >= 1:
            combined = max(combined, 0.48)

        combined = max(0.0, min(1.0, combined))
        fakeness = round(combined * 100, 1)

        # Calibrated real-world decision thresholds
        if combined >= 0.50:
            raw_verdict = "LIKELY FAKE"
        elif combined >= 0.28:
            raw_verdict = "UNCERTAIN / NEEDS VERIFICATION"
        else:
            raw_verdict = "LIKELY REAL"

        credibility_score = round(100 - fakeness, 1)
        clean_verdict = VERDICT_MAP.get(raw_verdict, "UNVERIFIED")

        # Compile red flags
        flags = list(rules["flags"]) if rules["flags"] else []
        if ml_explanation.get("fake_signals") and (ml_pred and ml_pred["p_fake"] >= 0.45):
            top_words = ", ".join(f"'{w}'" for w in ml_explanation["fake_signals"][:4])
            flags.append(f"AI classifier identified language patterns characteristic of misinformation: {top_words}")

        if not flags:
            flags.append("No obvious red flags detected by the heuristic or ML engines.")

        # Human-readable summary
        if ml_pred:
            ml_line = (
                f"The ML classifier (trained on 44,000+ verified and debunked articles) estimates a "
                f"{ml_pred['p_fake'] * 100:.0f}% chance this text exhibits misinformation characteristics "
                f"(vs {ml_pred['p_real'] * 100:.0f}% credible news style)."
            )
        else:
            ml_line = "ML model not trained yet -- scored using rule-based heuristics only."

        cue_note = ""
        if ml_explanation.get("fake_signals") and ml_component >= 0.60:
            cue_note = f" Key detected misinformation markers include: {', '.join(ml_explanation['fake_signals'][:3])}."
        elif ml_explanation.get("real_signals") and ml_component <= 0.40:
            cue_note = f" Key journalistic phrasing detected includes: {', '.join(ml_explanation['real_signals'][:3])}."

        summary = (
            f"{ml_line}{cue_note} Combined with {len(rules['flags'])} rule-based signal(s), the overall "
            f"verdict is '{raw_verdict}' ({fakeness:.1f}% estimated fake-likelihood, {credibility_score:.1f}/100 credibility). "
            "This is an automated statistical and heuristic assessment -- always cross-check important claims against trusted primary sources."
        )

        snippet = text.strip()
        claims = [snippet[:300] + ("..." if len(snippet) > 300 else "")]

        sources: List[str] = []
        domain = rules.get("domain")
        if domain:
            sources.append(domain)
        for s in FALLBACK_SOURCES:
            if s not in sources:
                sources.append(s)

        return {
            "score": credibility_score,
            "verdict": clean_verdict,
            "raw_verdict": raw_verdict,
            "confidence_percent": fakeness,
            "summary": summary,
            "claims": claims,
            "red_flags": flags,
            "sources": sources[:6],
            "ml_prediction": ml_pred,
            "ml_explanation": ml_explanation,
            "rule_based": rules,
        }
