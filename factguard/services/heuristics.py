"""FactGuard Rule-Based Heuristic Detection Engine.

Evaluates text against clickbait vocabulary, emotional intensity, vague sourcing patterns,
formatting signals, and domain credibility lists.
"""

import re
from typing import Dict, List, Optional

from factguard.services.lexicons import LexiconStore


class HeuristicsEngine:
    """Rule-based engine providing red flag detection and suspicion scoring."""

    def __init__(self, lexicons: Optional[LexiconStore] = None):
        self.lexicons = lexicons or LexiconStore()

    @staticmethod
    def extract_domain(text_or_url: str) -> Optional[str]:
        """Extracts a domain name from URL or text."""
        match = re.search(r"https?://(?:www\.)?([^/\s]+)", text_or_url)
        if match:
            return match.group(1).lower()
        match = re.search(r"\b([a-z0-9-]+\.(?:com|net|org|co\.uk|tv|io))\b", text_or_url.lower())
        return match.group(1) if match else None

    def analyze(self, text: str) -> Dict[str, any]:
        """Analyzes text and returns suspicion score (0-100), detected flags, and domain."""
        if not text:
            return {"suspicion_score": 0, "flags": [], "domain": None}

        original = text
        lower = text.lower()
        flags: List[str] = []
        score = 0

        # 1. Clickbait phrases
        hits = [p for p in self.lexicons.clickbait_phrases if p in lower]
        if hits:
            score += min(30, 8 * len(hits))
            flags.append(f"Clickbait phrasing detected: {', '.join(hits[:5])}")

        # 2. Emotionally charged vocabulary
        emo_hits = [
            w for w in self.lexicons.emotional_words
            if re.search(rf"\b{re.escape(w)}\b", lower)
        ]
        if emo_hits:
            score += min(20, 5 * len(emo_hits))
            flags.append(f"Highly emotional language: {', '.join(emo_hits[:5])}")

        # 3. Vague or unnamed sourcing
        vague_hits = [p for p in self.lexicons.suspicious_patterns if re.search(p, lower)]
        if vague_hits:
            score += min(20, 7 * len(vague_hits))
            flags.append("Vague or unnamed sourcing (e.g. 'sources say', 'some people claim')")

        # 4. Excessive punctuation / ALL CAPS
        exclam = original.count("!")
        if exclam >= 3:
            score += min(15, exclam * 2)
            flags.append(f"Excessive exclamation marks ({exclam})")

        words = re.findall(r"[A-Za-z]{3,}", original)
        caps_words = [w for w in words if w.isupper()]
        if words and (len(caps_words) / len(words) > 0.08):
            score += 10
            flags.append(f"Unusually high ratio of ALL-CAPS words ({len(caps_words)})")

        # 5. Statistics cited without attribution
        if re.search(r"\b\d{2,3}%\b", lower) and not any(k in lower for k in ("study", "survey", "report")):
            score += 8
            flags.append("Statistic cited with no named study/survey/report")

        # 6. Domain credibility lookup
        domain = self.extract_domain(original)
        if domain:
            if domain in self.lexicons.low_credibility_domains:
                score += 35
                flags.append(f"'{domain}' is on a known low-credibility source list")
            elif domain in self.lexicons.high_credibility_domains:
                score -= 25
                flags.append(f"'{domain}' is a widely recognized, high-credibility outlet")

        normalized_score = max(0, min(100, score))
        return {
            "suspicion_score": normalized_score,
            "flags": flags,
            "domain": domain,
        }
