"""RSS feed fetcher using feedparser."""

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import feedparser
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger("ai_insight")


def _clean_html(raw_html: str) -> str:
    """Strip HTML tags and return plain text."""
    return BeautifulSoup(raw_html, "html.parser").get_text(separator=" ", strip=True)


def _extract_summary(entry: Any, max_chars: int = 300) -> str:
    """Extract a summary from an RSS entry, falling back to content snippet."""
    if hasattr(entry, "summary") and entry.summary:
        text = _clean_html(entry.summary)
        return text[:max_chars]
    if hasattr(entry, "content") and entry.content:
        text = _clean_html(entry.content[0].value)
        return text[:max_chars]
    if hasattr(entry, "description") and entry.description:
        text = _clean_html(entry.description)
        return text[:max_chars]
    return ""


def _parse_publish_time(entry: Any) -> datetime:
    """Parse publish time from entry, fallback to now."""
    if hasattr(entry, "published_parsed") and entry.published_parsed:
        from time import mktime

        return datetime.fromtimestamp(mktime(entry.published_parsed), tz=timezone.utc)
    if hasattr(entry, "updated_parsed") and entry.updated_parsed:
        from time import mktime

        return datetime.fromtimestamp(mktime(entry.updated_parsed), tz=timezone.utc)
    return datetime.now(tz=timezone.utc)


def fetch_source(source: Dict[str, Any], timeout: int = 30) -> List[Dict[str, Any]]:
    """Fetch articles from a single RSS source.

    Args:
        source: Source dict with 'name', 'url', 'language', 'lang_group'.
        timeout: HTTP request timeout in seconds.

    Returns:
        List of raw article dicts (pre-NewsItem, just identity + content).
    """
    articles: List[Dict[str, Any]] = []
    source_name = source["name"]
    source_url = source["url"]
    language = source["language"]

    logger.info(f"Fetching: {source_name} ({source_url})")

    try:
        resp = requests.get(source_url, timeout=timeout, headers={
            "User-Agent": "DailyAIInsight/1.0 (RSS Reader)"
        })
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)
    except requests.RequestException as e:
        logger.warning(f"HTTP error fetching {source_name}: {e}")
        return articles
    except Exception as e:
        logger.warning(f"Parse error for {source_name}: {e}")
        return articles

    if feed.bozo and not feed.entries:
        logger.warning(f"Malformed feed {source_name}: {feed.bozo_exception}")
        return articles

    for entry in feed.entries:
        title = getattr(entry, "title", "").strip()
        link = getattr(entry, "link", "")
        if not title or not link:
            continue

        article_id = str(uuid.uuid4())
        articles.append({
            "id": article_id,
            "source_url": link,
            "source_name": source_name,
            "language": language,
            "publish_time": _parse_publish_time(entry).isoformat(),
            "fetch_time": datetime.now(tz=timezone.utc).isoformat(),
            "title": title,
            "summary": _extract_summary(entry),
        })

    logger.info(f"  {source_name}: {len(articles)} articles")
    return articles


def deduplicate(articles: List[Dict[str, Any]], threshold: float = 0.85) -> List[Dict[str, Any]]:
    """Remove near-duplicate articles by title similarity.

    Uses difflib.SequenceMatcher for fuzzy matching.
    """
    from difflib import SequenceMatcher

    if len(articles) <= 1:
        return articles

    kept: List[Dict[str, Any]] = []
    for article in articles:
        title = article["title"]
        is_dup = False
        for existing in kept:
            ratio = SequenceMatcher(None, title, existing["title"]).ratio()
            if ratio >= threshold:
                is_dup = True
                break
        if not is_dup:
            kept.append(article)

    removed = len(articles) - len(kept)
    if removed > 0:
        logger.info(f"Deduplication: removed {removed} near-duplicates")
    return kept
