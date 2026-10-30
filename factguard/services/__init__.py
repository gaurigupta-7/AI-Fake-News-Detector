"""FactGuard Services Package.
"""

from factguard.services.detector import DetectorService
from factguard.services.heuristics import HeuristicsEngine
from factguard.services.lexicons import LexiconStore
from factguard.services.ml_pipeline import MLPipeline, clean_text
from factguard.services.scraper import extract_text_from_html, scrape_url

__all__ = [
    "DetectorService",
    "HeuristicsEngine",
    "LexiconStore",
    "MLPipeline",
    "clean_text",
    "extract_text_from_html",
    "scrape_url",
]
