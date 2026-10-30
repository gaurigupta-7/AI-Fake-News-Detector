"""Unit tests for FactGuard Explainable AI (LIME) and Subword Pipeline.
"""

import unittest
from config import MODEL_PATH
from factguard.services.detector import DetectorService
from factguard.services.explainability import XAIExplainer
from factguard.services.heuristics import HeuristicsEngine
from factguard.services.lexicons import LexiconStore
from factguard.services.ml_pipeline import MLPipeline, clean_text


class TestExplainabilityAndSubwords(unittest.TestCase):
    def setUp(self):
        self.pipeline = MLPipeline(MODEL_PATH)
        if MODEL_PATH.exists():
            self.pipeline.load(MODEL_PATH)
        self.heuristics = HeuristicsEngine(LexiconStore())
        self.detector = DetectorService(self.pipeline, self.heuristics)
        self.explainer = XAIExplainer()

    def test_clean_text_strips_datelines_and_watermarks(self):
        raw = "WASHINGTON (Reuters) - Donald Trump on October 25, 2020 said the economy is strong."
        cleaned = clean_text(raw)
        self.assertNotIn("reuters", cleaned)
        self.assertNotIn("october 25, 2020", cleaned)
        self.assertIn("donald trump", cleaned)
        self.assertIn("economy", cleaned)

    def test_explainer_generates_token_weights(self):
        if not self.pipeline.is_trained:
            self.skipTest("Model not trained or serialized.")

        claim = "Breaking bombshell: secret memo leaked today exposing election corruption."
        exp = self.pipeline.explain_prediction(claim)
        self.assertIn("method", exp)
        self.assertIn("summary", exp)
        self.assertIn("token_weights", exp)
        self.assertIsInstance(exp["token_weights"], list)
        self.assertGreater(len(exp["token_weights"]), 0)

        # Check token weight dictionary structure
        first_token = exp["token_weights"][0]
        self.assertIn("word", first_token)
        self.assertIn("weight", first_token)
        self.assertIn("polarity", first_token)
        self.assertIn("impact_percent", first_token)

    def test_subword_resilience_to_typos(self):
        if not self.pipeline.is_trained:
            self.skipTest("Model not trained or serialized.")

        clean_claim = "The presidential election committee scheduled official votes for parliament next week."
        typo_claim = "The presidenttial electtion committtee scheduuled officiall votes for parliammmment next week."

        clean_pred = self.pipeline.predict_proba(clean_claim)
        typo_pred = self.pipeline.predict_proba(typo_claim)

        # Verify that both recognize the underlying semantic context with subword character n-grams
        self.assertAlmostEqual(clean_pred["p_real"], typo_pred["p_real"], delta=0.35)

    def test_detector_service_includes_ml_explanation(self):
        text = "Emergency advisory: immediate curfew imposed nationwide by defense ministry."
        res = self.detector.analyze(text)
        self.assertIn("ml_explanation", res)
        self.assertIn("token_weights", res["ml_explanation"])


if __name__ == "__main__":
    unittest.main()
