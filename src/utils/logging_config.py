"""Structured logging setup with per-stage timing."""

import logging
import sys
import time
from contextlib import contextmanager
from typing import Any, Dict


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure root logger with structured output format."""
    logger = logging.getLogger("ai_insight")
    logger.setLevel(level)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


@contextmanager
def stage_timer(logger: logging.Logger, stage_name: str) -> Dict[str, Any]:
    """Context manager that logs stage start/end with elapsed time.

    Yields a stats dict that gets populated with timing and status.
    """
    stats: Dict[str, Any] = {"stage": stage_name, "status": "started"}
    logger.info(f"[{stage_name}] Starting...")
    t_start = time.perf_counter()

    try:
        yield stats
        stats["status"] = "completed"
    except Exception as e:
        stats["status"] = "failed"
        stats["error"] = str(e)
        logger.error(f"[{stage_name}] Failed: {e}")
        raise
    finally:
        elapsed = time.perf_counter() - t_start
        stats["duration_seconds"] = round(elapsed, 3)
        logger.info(f"[{stage_name}] {stats['status']} in {elapsed:.3f}s")
