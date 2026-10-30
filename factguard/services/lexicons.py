"""FactGuard Lexicon Management.

Loads heuristic dictionaries, regular expression patterns, and domain lists from JSON files.
"""

import json
from pathlib import Path
from typing import Dict, List, Set

from config import LEXICONS_DIR


class LexiconStore:
    """Loads and caches lexicon data for the heuristics engine."""

    def __init__(self, directory: Path = LEXICONS_DIR):
        self.directory = Path(directory)
        self.clickbait_phrases: List[str] = []
        self.emotional_words: List[str] = []
        self.suspicious_patterns: List[str] = []
        self.low_credibility_domains: Set[str] = set()
        self.high_credibility_domains: Set[str] = set()
        self.load()

    def load(self) -> None:
        """Loads all lexicon JSON files, falling back to embedded defaults if absent."""
        self.clickbait_phrases = self._load_json(
            self.directory / "clickbait.json",
            default=[
                "you won't believe", "shocking", "mind-blowing", "what happened next",
                "doctors hate", "one weird trick", "goes viral", "breaking:", "exposed",
                "the truth about", "they don't want you to know", "secret", "banned",
                "miracle cure", "instantly", "this changes everything", "gone wrong",
                "will blow your mind", "number 5 will shock you", "top secret",
                "leaked", "conspiracy", "cover-up", "wake up", "share before it's",
                "deleted", "censored", "mainstream media won't tell you",
            ],
        )

        self.emotional_words = self._load_json(
            self.directory / "emotional_words.json",
            default=[
                "outrage", "furious", "terrifying", "horrific", "devastating", "explosive",
                "bombshell", "slams", "destroys", "annihilates", "meltdown", "chaos",
                "panic", "hysteria", "catastrophe", "apocalyptic", "unbelievable",
                "insane", "crazy", "sensational",
            ],
        )

        self.suspicious_patterns = self._load_json(
            self.directory / "suspicious_patterns.json",
            default=[
                r"\bsources say\b",
                r"\bsome people (say|claim|believe)\b",
                r"\bexperts (say|claim|believe)\b(?!.*\bat\b.*\buniversity\b)",
                r"\bit is (widely )?believed\b",
                r"\bmany (are saying|believe|claim)\b",
                r"\banonymous (source|official|insider)\b",
                r"\ba friend of a friend\b",
                r"\beveryone knows\b",
                r"\bpeople are saying\b",
            ],
        )

        domain_data = self._load_json(
            self.directory / "domains.json",
            default={
                "low_credibility": [
                    "yournewswire.com", "worldtruth.tv", "beforeitsnews.com", "infowars.com",
                    "naturalnews.com", "empirenews.net", "theonion.com", "clickhole.com",
                    "newspunch.com", "trueactivist.com", "conservativebeaver.com",
                ],
                "high_credibility": [
                    "reuters.com", "apnews.com", "bbc.com", "bbc.co.uk", "npr.org",
                    "nature.com", "science.org", "wsj.com", "nytimes.com",
                    "washingtonpost.com", "theguardian.com", "afp.com", "pbs.org",
                    "economist.com", "bloomberg.com",
                ],
            },
        )
        self.low_credibility_domains = set(domain_data.get("low_credibility", []))
        self.high_credibility_domains = set(domain_data.get("high_credibility", []))

    def _load_json(self, path: Path, default):
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return default
        return default
