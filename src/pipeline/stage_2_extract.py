"""Stage 2: Structured extraction — pre-extraction + validation.

This stage runs the pre-extraction pipeline and prepares data for
Claude-powered structured extraction (via Skill in harness mode).

In standalone mode (without Claude), it provides the pre-extraction results
as a baseline structured representation.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from ..analysis.extractor import (
    pre_extract_article,
    guess_sentiment,
    guess_categories,
    guess_impact_level,
    guess_scores,
)
from ..utils.config import load_config

logger = logging.getLogger("ai_insight")


def _load_filtered(date_str: str) -> Dict[str, Any]:
    """Load Stage 1 output (AI-related articles only)."""
    path = Path(f"data/filtered/filtered_news_{date_str}.json")
    if not path.exists():
        raise FileNotFoundError(f"Stage 1 output not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_extracted(articles: List[Dict[str, Any]], date_str: str) -> Path:
    """Save Stage 2 output."""
    output_dir = Path("data/extracted")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"extracted_news_{date_str}.json"

    # Build statistics
    categories_count: Dict[str, int] = {}
    sentiment_count: Dict[str, int] = {}
    for article in articles:
        for cat in article.get("categories", []):
            categories_count[cat] = categories_count.get(cat, 0) + 1
        sent = article.get("sentiment", "unknown")
        sentiment_count[sent] = sentiment_count.get(sent, 0) + 1

    result = {
        "date": date_str,
        "total_count": len(articles),
        "categories_distribution": categories_count,
        "sentiment_distribution": sentiment_count,
        "articles": articles,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    logger.info(f"Stage 2 complete: {len(articles)} articles extracted to {output_path}")
    return output_path


def extract_news(date_str: str, config_path: str | None = None) -> Dict[str, Any]:
    """Stage 2 entry point: structured extraction of AI-related articles.

    Strategy:
        1. Load filtered (AI-related) articles from Stage 1
        2. Run pre-extraction (regex + keyword matching) on each article
        3. In harness mode, Claude validates and enriches via Skill
        4. In standalone mode, pre-extraction results serve as baseline

    This is the most critical stage — it transforms unstructured text
    into the structured NewsItem schema.

    Args:
        date_str: Date string YYYY-MM-DD
        config_path: Optional explicit config path

    Returns:
        Dict with extracted results
    """
    config = load_config(config_path)
    logger.info(f"Stage 2: Extracting structured data for {date_str}")

    filtered_data = _load_filtered(date_str)
    ai_articles = [
        a for a in filtered_data.get("articles", [])
        if a.get("is_ai_related")
    ]

    if not ai_articles:
        logger.warning("No AI-related articles to extract")
        return _save_extracted([], date_str)

    logger.info(f"Extracting {len(ai_articles)} AI-related articles")

    # Pre-extraction phase (rule-based, no Claude needed)
    for article in ai_articles:
        pre_extract_article(article)

        # Build full text for heuristic analysis
        full_text = f"{article.get('title', '')}\n{article.get('summary', '')}"

        # Use pre-extraction results; apply heuristics for Claude-populated fields
        if "entities" not in article:
            article["entities"] = article.get("pre_extracted_entities", [])
        if "ai_technologies" not in article:
            article["ai_technologies"] = article.get("pre_extracted_technologies", [])
        if "ai_domains" not in article:
            article["ai_domains"] = article.get("pre_extracted_domains", [])
        if "keywords" not in article:
            article["keywords"] = article.get("pre_extracted_keywords", [])
        if "sentiment" not in article or article["sentiment"] is None:
            article["sentiment"] = guess_sentiment(full_text)
        if "impact_level" not in article or article["impact_level"] is None:
            article["impact_level"] = guess_impact_level(full_text)
        if "categories" not in article or not article["categories"]:
            article["categories"] = guess_categories(full_text)

        # Apply heuristic scores (only if not set by Claude)
        scores = guess_scores(full_text)
        if article.get("novelty_score", 0) == 0:
            article["novelty_score"] = scores["novelty_score"]
        if article.get("controversy_score", 0) == 0:
            article["controversy_score"] = scores["controversy_score"]
        if article.get("actionability_score", 0) == 0:
            article["actionability_score"] = scores["actionability_score"]

        if "risk_signals" not in article:
            article["risk_signals"] = []
        if "opportunity_signals" not in article:
            article["opportunity_signals"] = []

        # Remove pre-extraction intermediates from output
        article.pop("pre_extracted_entities", None)
        article.pop("pre_extracted_technologies", None)
        article.pop("pre_extracted_domains", None)
        article.pop("pre_extracted_keywords", None)

    return _save_extracted(ai_articles, date_str)
