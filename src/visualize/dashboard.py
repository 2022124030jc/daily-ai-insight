"""Combined visualization dashboard — run all chart generators."""

import logging
from pathlib import Path
from typing import Any, Dict, List

from .charts import category_bar_chart, sentiment_pie_chart, source_coverage_bar, trend_radar_chart
from .wordcloud_gen import generate_wordcloud

logger = logging.getLogger("ai_insight")


def generate_all_charts(
    articles: List[Dict[str, Any]],
    trends: List[Dict[str, Any]],
    date_str: str,
    output_dir: str = "output/charts",
) -> List[Dict[str, str]]:
    """Generate all charts for the daily report.

    Args:
        articles: Extracted articles
        trends: Trend judgments
        date_str: Date string YYYY-MM-DD
        output_dir: Output directory for chart images

    Returns:
        List of dicts with title and path for each generated chart
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    charts = []

    chart_specs = [
        ("category_bar_chart", f"category_dist_{date_str}.png", "Category Distribution"),
        ("sentiment_pie_chart", f"sentiment_{date_str}.png", "Sentiment Analysis"),
        ("source_coverage_bar", f"source_coverage_{date_str}.png", "Source Coverage"),
    ]

    generators = {
        "category_bar_chart": lambda p: category_bar_chart(articles, p, date_str),
        "sentiment_pie_chart": lambda p: sentiment_pie_chart(articles, p, date_str),
        "source_coverage_bar": lambda p: source_coverage_bar(articles, p, date_str),
    }

    for func_name, filename, title in chart_specs:
        try:
            filepath = output_path / filename
            generator = generators[func_name]
            generator(filepath)
            charts.append({"title": title, "path": f"charts/{filename}"})
        except Exception as e:
            logger.warning(f"Chart {title} failed: {e}")

    # Word cloud
    try:
        wc_path = output_path / f"wordcloud_{date_str}.png"
        generate_wordcloud(articles, wc_path, date_str)
        charts.append({"title": "Keyword Word Cloud", "path": f"charts/wordcloud_{date_str}.png"})
    except Exception as e:
        logger.warning(f"Word cloud failed: {e}")

    # Trend radar
    try:
        radar_path = output_path / f"trend_radar_{date_str}.png"
        trend_radar_chart(trends, radar_path, date_str)
        charts.append({"title": "Trend Radar", "path": f"charts/trend_radar_{date_str}.png"})
    except Exception as e:
        logger.warning(f"Trend radar failed: {e}")

    logger.info(f"Generated {len(charts)} charts in {output_dir}")
    return charts
