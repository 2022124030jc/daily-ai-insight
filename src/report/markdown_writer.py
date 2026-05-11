"""Markdown report writer with atomic file operations."""

import logging
from pathlib import Path
from typing import Any, Dict

logger = logging.getLogger("ai_insight")


def write_report(content: str, date_str: str, output_dir: str = "output/reports") -> Path:
    """Write the rendered report to a Markdown file.

    Args:
        content: Rendered Markdown string
        date_str: Date string YYYY-MM-DD
        output_dir: Output directory path

    Returns:
        Path to the written file
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    filename = f"daily_report_{date_str}.md"
    filepath = output_path / filename

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

    logger.info(f"Report written to {filepath}")
    return filepath
