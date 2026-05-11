"""Stage 0: Collect raw news from RSS sources, with sample data fallback."""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from ..collector.rss_fetcher import deduplicate, fetch_source
from ..collector.sample_data import get_sample_articles
from ..collector.sources import get_sources
from ..utils.config import load_config

logger = logging.getLogger("ai_insight")


def collect_from_rss(config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Fetch articles from all configured RSS sources."""
    sources = get_sources(config)
    all_articles: List[Dict[str, Any]] = []
    timeout = config.get("pipeline", {}).get("rss_fetch_timeout", 30)

    for source in sources:
        try:
            articles = fetch_source(source, timeout=timeout)
            all_articles.extend(articles)
        except Exception as e:
            logger.warning(f"Failed to fetch {source['name']}: {e}")

    return all_articles


def collect(date_str: str, config_path: str | None = None) -> Dict[str, Any]:
    """Stage 0 entry point: collect news from all sources.

    Strategy:
        1. Try RSS sources first
        2. If not enough articles (min 10), supplement with sample data
        3. Deduplicate
        4. Save to data/raw/

    Args:
        date_str: Date string YYYY-MM-DD
        config_path: Optional explicit config path

    Returns:
        Dict with 'articles' list and 'source' ("rss" | "sample" | "mixed")
    """
    config = load_config(config_path)
    min_articles = config.get("pipeline", {}).get("min_articles_total", 10)

    logger.info(f"Stage 0: Collecting news for {date_str}")

    # Try RSS first
    articles = collect_from_rss(config)
    rss_count = len(articles)
    logger.info(f"RSS fetch returned {rss_count} articles")

    use_sample = False
    if rss_count < min_articles:
        logger.info(f"RSS count ({rss_count}) below minimum ({min_articles}), using sample data")
        samples = get_sample_articles()
        articles.extend(samples)
        use_sample = True

    # Deduplicate
    articles = deduplicate(articles)

    # Save
    output_dir = Path("data/raw")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"raw_news_{date_str}.json"

    result = {
        "date": date_str,
        "fetched_at": datetime.now(tz=timezone.utc).isoformat(),
        "total_count": len(articles),
        "source": "mixed" if use_sample else "rss",
        "rss_count": rss_count,
        "articles": articles,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    logger.info(f"Stage 0 complete: {len(articles)} articles saved to {output_path}")
    return result
