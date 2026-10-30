"""Unit tests for FactGuard Combined Detector Service.
"""

import unittest
from config import MODEL_PATH
from factguard.services.detector import DetectorService
from factguard.services.heuristics import HeuristicsEngine
from factguard.services.lexicons import LexiconStore
from factguard.services.ml_pipeline import MLPipeline


class TestDetectorService(unittest.TestCase):
    def setUp(self):
        self.pipeline = MLPipeline(MODEL_PATH)
        if MODEL_PATH.exists():
            self.pipeline.load(MODEL_PATH)
        self.heuristics = HeuristicsEngine(LexiconStore())
        self.detector = DetectorService(self.pipeline, self.heuristics)

    def test_empty_text_raises_value_error(self):
        with self.assertRaises(ValueError):
            self.detector.analyze("")

    def test_detection_structure(self):
        text = "The Federal Reserve raised interest rates by a quarter point on Wednesday."
        result = self.detector.analyze(text)
        self.assertIn("score", result)
        self.assertIn("verdict", result)
        self.assertIn("summary", result)
        self.assertIn("claims", result)
        self.assertIn("red_flags", result)
        self.assertIn("sources", result)
        self.assertGreaterEqual(result["score"], 0)
        self.assertLessEqual(result["score"], 100)

    def test_clickbait_scoring(self):
        fake_text = "SHOCKING: Doctors hate this one weird trick! Government secretly banned this miracle cure!!!"
        result = self.detector.analyze(fake_text)
        self.assertIn(result["verdict"], ["FAKE", "UNVERIFIED"])
        self.assertGreaterEqual(len(result["red_flags"]), 1)


if __name__ == "__main__":
    unittest.main()
