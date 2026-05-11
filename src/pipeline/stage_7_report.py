"""Stage 7: Report compilation — assemble all pipeline outputs into a daily report."""

import json
import logging
from pathlib import Path
from typing import Any, Dict

from ..report.markdown_writer import write_report
from ..report.template import build_report_data, render_report
from ..utils.config import load_config

logger = logging.getLogger("ai_insight")


def _load_json(path: Path) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def compile_report(
    date_str: str,
    pipeline_stats: Dict[str, Any],
    config_path: str | None = None,
) -> Dict[str, Any]:
    """Stage 7 entry point: compile all pipeline outputs into a polished daily report.

    Strategy:
        1. Load all stage outputs (clusters, analyses, trends, risks, articles)
        2. Build unified report data dictionary
        3. Render via Jinja2 template
        4. Write Markdown to output/reports/

    Args:
        date_str: Date string YYYY-MM-DD
        pipeline_stats: Timing and status from orchestrator
        config_path: Optional explicit config path

    Returns:
        Dict with report metadata
    """
    config = load_config(config_path)
    logger.info(f"Stage 7: Compiling report for {date_str}")

    # Load all stage outputs
    try:
        clusters = _load_json(Path(f"data/clustered/clusters_{date_str}.json")).get("clusters", [])
        analyses = _load_json(Path(f"data/analyzed/analysis_{date_str}.json")).get("analyses", [])
        trends = _load_json(Path(f"data/trends/trends_{date_str}.json")).get("trends", [])
        risks = _load_json(Path(f"data/risks/risks_{date_str}.json")).get("assessments", [])
        articles = _load_json(Path(f"data/extracted/extracted_news_{date_str}.json")).get("articles", [])
    except FileNotFoundError as e:
        logger.error(f"Missing stage output: {e}")
        raise

    # Build chart paths (will be filled by Stage 8, placeholders for now)
    chart_paths = [
        {"title": "Category Distribution", "path": f"../charts/category_dist_{date_str}.png"},
        {"title": "Sentiment Analysis", "path": f"../charts/sentiment_{date_str}.png"},
        {"title": "Source Coverage", "path": f"../charts/source_coverage_{date_str}.png"},
        {"title": "Keyword Word Cloud", "path": f"../charts/wordcloud_{date_str}.png"},
        {"title": "Trend Radar", "path": f"../charts/trend_radar_{date_str}.png"},
    ]

    # Build report data
    report_data = build_report_data(
        date_str, clusters, analyses, trends, risks, articles,
        pipeline_stats, chart_paths,
    )

    # Render
    report_content = render_report(report_data)

    # Write
    output_path = write_report(report_content, date_str)

    logger.info(f"Stage 7 complete: report saved to {output_path}")
    return {"output_path": str(output_path), "content_length": len(report_content)}
