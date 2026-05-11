"""Stage 8: Visualization generation — produce all charts for the daily report."""

import json
import logging
from pathlib import Path
from typing import Any, Dict

from ..utils.config import load_config
from ..visualize.dashboard import generate_all_charts

logger = logging.getLogger("ai_insight")


def visualize(date_str: str, config_path: str | None = None) -> Dict[str, Any]:
    """Stage 8 entry point: generate all visualizations.

    Strategy:
        1. Load extracted articles and trends from prior stages
        2. Generate all chart types via dashboard module
        3. Charts saved to output/charts/

    Args:
        date_str: Date string YYYY-MM-DD
        config_path: Optional explicit config path

    Returns:
        Dict with chart metadata
    """
    config = load_config(config_path)
    logger.info(f"Stage 8: Generating visualizations for {date_str}")

    # Load required data
    articles_path = Path(f"data/extracted/extracted_news_{date_str}.json")
    trends_path = Path(f"data/trends/trends_{date_str}.json")

    if not articles_path.exists():
        logger.error(f"Stage 2 output not found: {articles_path}")
        raise FileNotFoundError(f"Stage 2 output not found: {articles_path}")

    with open(articles_path, "r", encoding="utf-8") as f:
        articles = json.load(f).get("articles", [])

    trends = []
    if trends_path.exists():
        with open(trends_path, "r", encoding="utf-8") as f:
            trends = json.load(f).get("trends", [])

    # Generate all charts
    chart_paths = generate_all_charts(articles, trends, date_str)

    logger.info(f"Stage 8 complete: {len(chart_paths)} charts generated")
    return {"chart_count": len(chart_paths), "charts": chart_paths}
