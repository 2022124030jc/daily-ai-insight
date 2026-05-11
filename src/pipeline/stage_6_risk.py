"""Stage 6: Risk and opportunity assessment."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from ..analysis.risk_assessor import assess_article
from ..utils.config import load_config

logger = logging.getLogger("ai_insight")


def _load_extracted(date_str: str) -> Dict[str, Any]:
    path = Path(f"data/extracted/extracted_news_{date_str}.json")
    if not path.exists():
        raise FileNotFoundError(f"Stage 2 output not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_risks(risks: List[Dict[str, Any]], date_str: str) -> Path:
    output_dir = Path("data/risks")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"risks_{date_str}.json"

    # Aggregate risk and opportunity counts
    total_risks = sum(len(r.get("risk_signals", [])) for r in risks)
    total_opportunities = sum(len(r.get("opportunity_signals", [])) for r in risks)

    result = {
        "date": date_str,
        "total_articles_assessed": len(risks),
        "total_risk_signals": total_risks,
        "total_opportunity_signals": total_opportunities,
        "assessments": risks,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    logger.info(
        f"Stage 6 complete: {total_risks} risks, {total_opportunities} opportunities "
        f"from {len(risks)} articles"
    )
    return output_path


def assess_risks(date_str: str, config_path: str | None = None) -> Dict[str, Any]:
    """Stage 6 entry point: identify risk and opportunity signals.

    Strategy:
        1. Load extracted articles from Stage 2
        2. Pattern-based pre-detection for each article
        3. In harness mode: Claude validates and enriches signals

    Args:
        date_str: Date string YYYY-MM-DD
        config_path: Optional explicit config path

    Returns:
        Dict with risk/opportunity assessment results
    """
    config = load_config(config_path)
    logger.info(f"Stage 6: Assessing risks/opportunities for {date_str}")

    extracted_data = _load_extracted(date_str)
    articles = extracted_data.get("articles", [])

    if not articles:
        logger.warning("No articles to assess")
        return _save_risks([], date_str)

    # Assess each article
    assessments = []
    for article in articles:
        assessment = assess_article(article)

        # Merge signals back into article in memory (for downstream use)
        if assessment["risk_signals"]:
            article["risk_signals"] = assessment["risk_signals"]
        if assessment["opportunity_signals"]:
            article["opportunity_signals"] = assessment["opportunity_signals"]

        assessments.append(assessment)

    return _save_risks(assessments, date_str)
