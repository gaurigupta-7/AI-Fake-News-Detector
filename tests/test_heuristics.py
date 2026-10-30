"""Unit tests for FactGuard Heuristics Engine.
"""

import unittest
from factguard.services.heuristics import HeuristicsEngine
from factguard.services.lexicons import LexiconStore


class TestHeuristicsEngine(unittest.TestCase):
    def setUp(self):
        self.lexicons = LexiconStore()
        self.engine = HeuristicsEngine(self.lexicons)

    def test_extract_domain(self):
        self.assertEqual(
            self.engine.extract_domain("Visit https://www.reuters.com/news/123"),
            "reuters.com",
        )
        self.assertEqual(
            self.engine.extract_domain("Source: infowars.com"),
            "infowars.com",
        )

    def test_clickbait_detection(self):
        result = self.engine.analyze("You won't believe this shocking miracle cure that doctors hate!")
        self.assertGreater(result["suspicion_score"], 20)
        self.assertTrue(any("Clickbait" in f for f in result["flags"]))

    def test_emotional_words(self):
        result = self.engine.analyze("Terrifying catastrophe causes panic and devastating chaos.")
        self.assertGreater(result["suspicion_score"], 15)
        self.assertTrue(any("emotional" in f.lower() for f in result["flags"]))

    def test_vague_sourcing(self):
        result = self.engine.analyze("Sources say a secret deal was signed, people are saying.")
        self.assertGreater(result["suspicion_score"], 10)
        self.assertTrue(any("sourcing" in f.lower() for f in result["flags"]))

    def test_credible_domain(self):
        result = self.engine.analyze("Reported by https://apnews.com/article/123")
        self.assertTrue(any("high-credibility" in f for f in result["flags"]))

    def test_low_credibility_domain(self):
        result = self.engine.analyze("Published on http://beforeitsnews.com/story")
        self.assertTrue(any("low-credibility" in f for f in result["flags"]))


if __name__ == "__main__":
    unittest.main()
