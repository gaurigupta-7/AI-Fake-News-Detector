"""FactGuard Web Content Extraction Service.

Extracts sanitized plain text from URLs safely without external heavy dependencies.
"""

import html
import re
import urllib.error
import urllib.request


def extract_text_from_html(raw_html: str) -> str:
    """Strips script, style, tags, unescapes entities, and collapses whitespace."""
    raw_html = re.sub(r"(?is)<(script|style|noscript).*?>.*?</\1>", " ", raw_html)
    raw_html = re.sub(r"(?is)<!--.*?-->", " ", raw_html)
    text = re.sub(r"(?s)<[^>]+>", " ", raw_html)
    text = html.unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def scrape_url(url: str, timeout: int = 10, max_chars: int = 12000) -> str:
    """Fetches a web page URL and extracts readable body text."""
    url = url.strip()
    if not re.match(r"^https?://", url, re.IGNORECASE):
        raise ValueError("URL must start with http:// or https://")

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; FactGuardBot/2.0)"},
    )

    with urllib.request.urlopen(req, timeout=timeout) as resp:
        charset = resp.headers.get_content_charset() or "utf-8"
        raw_html = resp.read().decode(charset, errors="ignore")

    text = extract_text_from_html(raw_html)
    if not text:
        raise ValueError("Fetched web page but found no readable text content.")

    if len(text) > max_chars:
        text = text[:max_chars] + "..."

    return text
