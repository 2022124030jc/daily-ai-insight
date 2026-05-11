#!/usr/bin/env python
"""UserPromptSubmit hook: check pipeline stage output completeness + report quality.

Triggered before each user prompt submission. Scans data/ subdirectories,
reports which pipeline stages have been completed, and performs a quick
report completeness check if a report exists.

Exit codes:
  0: All clear (informational only, never blocks)
"""

import sys
from pathlib import Path

STAGE_DIRS = [
    ("0-collect", "data/raw"),
    ("1-filter", "data/filtered"),
    ("2-extract", "data/extracted"),
    ("3-cluster", "data/clustered"),
    ("4-analyze", "data/analyzed"),
    ("5-trend", "data/trends"),
    ("6-risk", "data/risks"),
    ("7-report", "output/reports"),
    ("8-visualize", "output/charts"),
]

_PLACEHOLDER_PATTERNS = [
    "待Claude生成",
    "pending Claude synthesis",
    "Pattern match:",
]

_REQUIRED_SECTIONS = [
    "摘要 / Executive Summary",
    "今日热点 / Today's Hotspots",
    "趋势判断 / Trend Dashboard",
    "风险与机会 / Risk & Opportunity",
]


def check_stages() -> dict:
    """Check which stages have output files."""
    status = {}
    today = None
    for stage_name, dir_path in STAGE_DIRS:
        path = Path(dir_path)
        if not path.exists():
            status[stage_name] = "not_started"
            continue

        files = list(path.glob("*"))
        if not files:
            status[stage_name] = "empty"
            continue

        status[stage_name] = f"{len(files)} files"

        # Detect date from report files for quality check
        if stage_name == "7-report" and today is None:
            for f in files:
                if "daily_report_" in f.name:
                    today = f.name.replace("daily_report_", "").replace(".md", "")
                    break

    if today:
        status["_detected_date"] = today
    return status


def check_report_quality(date_str: str) -> list:
    """Quick report completeness check. Returns list of warnings."""
    warnings = []
    report_path = Path(f"output/reports/daily_report_{date_str}.md")
    if not report_path.exists():
        return warnings

    content = report_path.read_text(encoding="utf-8")

    # Check required sections
    for section in _REQUIRED_SECTIONS:
        zh, en = section.split(" / ")
        if zh not in content and en not in content:
            warnings.append(f"缺失板块: {section}")

    # Check for placeholder text
    for pattern in _PLACEHOLDER_PATTERNS:
        if pattern in content:
            warnings.append(f"发现占位符: '{pattern}'")
            break

    return warnings


def main():
    status = check_stages()

    completed = sum(1 for k, v in status.items()
                    if not k.startswith("_") and isinstance(v, str) and v not in ("not_started", "empty"))
    total = len(STAGE_DIRS)

    print(f"[pipeline-status] {completed}/{total} stages have output")

    for stage, st in status.items():
        if stage.startswith("_"):
            continue
        icon = "+" if isinstance(st, str) and st not in ("not_started", "empty") else "-"
        print(f"  {icon} {stage}: {st}")

    # Quick report quality check
    date_str = status.get("_detected_date", "")
    if date_str:
        warnings = check_report_quality(date_str)
        if warnings:
            print(f"[report-quality] {len(warnings)} issue(s):")
            for w in warnings:
                print(f"  ! {w}")
        else:
            print(f"[report-quality] OK")

    sys.exit(0)


if __name__ == "__main__":
    main()
