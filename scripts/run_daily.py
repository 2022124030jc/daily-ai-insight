#!/usr/bin/env python
"""Daily AI Insight Pipeline Orchestrator.

Runs all 9 stages sequentially with timing, error handling, and resume support.

Usage:
    python scripts/run_daily.py [--date YYYY-MM-DD] [--stage STAGE_NAME]
    python scripts/run_daily.py --date 2026-05-11
    python scripts/run_daily.py --date 2026-05-11 --stage 3  # resume from stage 3
"""

import argparse
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from src.utils.config import load_config
from src.utils.logging_config import setup_logging

logger = setup_logging()

# Stage registry: (name, module_path, function_name)
STAGES = [
    ("0-collect", "src.pipeline.stage_0_collect", "collect"),
    ("1-filter", "src.pipeline.stage_1_filter", "filter_news"),
    ("2-extract", "src.pipeline.stage_2_extract", "extract_news"),
    ("3-cluster", "src.pipeline.stage_3_cluster", "cluster_news"),
    ("4-analyze", "src.pipeline.stage_4_analyze", "analyze_hotspots"),
    ("5-trend", "src.pipeline.stage_5_trend", "judge_trends"),
    ("6-risk", "src.pipeline.stage_6_risk", "assess_risks"),
    ("7-report", "src.pipeline.stage_7_report", "compile_report"),
    ("8-visualize", "src.pipeline.stage_8_visualize", "visualize"),
]


def run_stage(
    stage_name: str,
    module_path: str,
    func_name: str,
    date_str: str,
    pipeline_stats: Dict[str, Any],
    config: Dict[str, Any],
) -> Dict[str, Any]:
    """Run a single pipeline stage with timing and error handling."""
    import importlib

    logger.info(f"{'='*60}")
    logger.info(f"Running Stage {stage_name}")
    logger.info(f"{'='*60}")

    t_start = time.perf_counter()
    try:
        module = importlib.import_module(module_path)
        func = getattr(module, func_name)

        # Stage 7 (report) needs pipeline_stats
        if func_name == "compile_report":
            result = func(date_str, pipeline_stats)
        else:
            result = func(date_str)

        elapsed = time.perf_counter() - t_start
        pipeline_stats["stages"][stage_name] = {
            "status": "completed",
            "duration_seconds": round(elapsed, 3),
            "result": str(result)[:200],
        }
        logger.info(f"Stage {stage_name} completed in {elapsed:.3f}s")
        return result

    except Exception as e:
        elapsed = time.perf_counter() - t_start
        pipeline_stats["stages"][stage_name] = {
            "status": "failed",
            "duration_seconds": round(elapsed, 3),
            "error": str(e),
        }
        logger.error(f"Stage {stage_name} FAILED in {elapsed:.3f}s: {e}")
        raise


def main():
    parser = argparse.ArgumentParser(description="Daily AI Insight Pipeline")
    parser.add_argument(
        "--date",
        type=str,
        default=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        help="Report date in YYYY-MM-DD format (default: today)",
    )
    parser.add_argument(
        "--stage",
        type=int,
        default=0,
        help="Resume from a specific stage number (0-8, default: 0)",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to config.yaml (default: auto-detect)",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    date_str = args.date

    pipeline_stats: Dict[str, Any] = {
        "date": date_str,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "stages": {},
        "total_duration": 0,
    }

    total_start = time.perf_counter()

    logger.info(f"{'#'*60}")
    logger.info(f"Daily AI Insight Pipeline — {date_str}")
    logger.info(f"{'#'*60}")

    success = True
    for i, (stage_name, module_path, func_name) in enumerate(STAGES):
        if i < args.stage:
            logger.info(f"Skipping Stage {stage_name} (resuming from {args.stage})")
            continue

        try:
            run_stage(stage_name, module_path, func_name, date_str, pipeline_stats, config)
        except Exception:
            logger.error(f"Pipeline aborted at Stage {stage_name}")
            success = False
            break

    total_elapsed = time.perf_counter() - total_start
    pipeline_stats["total_duration"] = round(total_elapsed, 3)
    pipeline_stats["completed_at"] = datetime.now(timezone.utc).isoformat()
    pipeline_stats["success"] = success

    logger.info(f"{'#'*60}")
    if success:
        logger.info(f"Pipeline completed successfully in {total_elapsed:.3f}s")
        logger.info(f"Report: output/reports/daily_report_{date_str}.md")
        logger.info(f"Charts: output/charts/*.png")
    else:
        logger.error(f"Pipeline FAILED after {total_elapsed:.3f}s")
        logger.info("Check stage outputs in data/ for partial results")
    logger.info(f"{'#'*60}")

    # ── Post-pipeline validation ──
    logger.info(f"\n{'='*60}")
    logger.info("Post-Pipeline Validation")
    logger.info(f"{'='*60}")
    try:
        from src.pipeline.validate_pipeline import run_validation

        validation_result = run_validation(date_str, pipeline_stats)
        val_status = validation_result["status"]
        val_issues = validation_result["total_issues"]
        val_file = validation_result["attribution_file"]

        logger.info(
            f"Validation: {val_status} ({val_issues} issues) → {val_file}"
        )
        if val_issues > 0:
            for issue in validation_result["issues"]:
                logger.warning(
                    f"  [{issue['stage']}] {issue['type']}: {issue['detail'][:120]}"
                )
            if validation_result.get("failure_chain"):
                logger.info("Failure trace:")
                for line in validation_result.get("failure_chain", []):
                    logger.info(f"  {line}")
    except Exception as e:
        logger.error(f"Validation failed: {e}")
    logger.info(f"{'='*60}")

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
