"""Stage 1: AI relevance filtering — rule-based pre-filter + optional Claude review."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from ..analysis.classifier import classify_batch_rule
from ..utils.config import load_config

logger = logging.getLogger("ai_insight")


def _load_raw_news(date_str: str) -> Dict[str, Any]:
    """Load Stage 0 output."""
    path = Path(f"data/raw/raw_news_{date_str}.json")
    if not path.exists():
        raise FileNotFoundError(f"Stage 0 output not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_filtered(articles: List[Dict[str, Any]], date_str: str) -> Path:
    """Save Stage 1 output."""
    output_dir = Path("data/filtered")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"filtered_news_{date_str}.json"

    result = {
        "date": date_str,
        "total_count": len(articles),
        "ai_related_count": sum(1 for a in articles if a.get("is_ai_related")),
        "articles": articles,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    logger.info(f"Stage 1 complete: {result['ai_related_count']} AI-related out of {result['total_count']}")
    return output_path


def filter_news(date_str: str, config_path: str | None = None) -> Dict[str, Any]:
    """Stage 1 entry point: classify AI relevance of raw news articles.

    Strategy:
        1. Rule-based keyword matching for high-confidence classification
        2. Borderline articles marked for Claude review
        3. Non-AI articles are filtered out

    Args:
        date_str: Date string YYYY-MM-DD
        config_path: Optional explicit config path

    Returns:
        Dict with filtered results
    """
    config = load_config(config_path)
    zh_keywords = config.get("keywords", {}).get("zh", [])
    en_keywords = config.get("keywords", {}).get("en", [])
    threshold = 0.7

    logger.info(f"Stage 1: Filtering AI relevance for {date_str}")

    raw_data = _load_raw_news(date_str)
    articles = raw_data.get("articles", [])

    if not articles:
        logger.warning("No articles to filter")
        return {"date": date_str, "total_count": 0, "ai_related_count": 0, "articles": []}

    confident, borderline = classify_batch_rule(
        articles, zh_keywords, en_keywords, threshold
    )

    logger.info(
        f"Rule-based: {len(confident)} confident + {len(borderline)} borderline "
        f"(out of {len(articles)} total)"
    )

    # For borderline articles: if is_ai_related=True but low confidence,
    # keep them with their current classification but flag for review
    # (Claude review can be added here via skill/agent in harness mode)

    filtered = confident + borderline
    # Sort by relevance score descending, keep AI-related first
    filtered.sort(key=lambda a: a.get("ai_relevance_score", 0), reverse=True)

    return _save_filtered(filtered, date_str)
