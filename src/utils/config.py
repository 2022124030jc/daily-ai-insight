"""Configuration loader with env-var override support."""

import os
from pathlib import Path
from typing import Any, Dict

import yaml


def _find_config() -> Path:
    """Find config.yaml walking up from cwd to project root."""
    cwd = Path.cwd()
    for parent in [cwd] + list(cwd.parents):
        candidate = parent / "config.yaml"
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "config.yaml not found in current directory or any parent"
    )


def _override_from_env(config: Dict[str, Any], prefix: str = "AI_INSIGHT_") -> Dict[str, Any]:
    """Override config values from environment variables.

    Env vars like AI_INSIGHT_PIPELINE_BATCH_SIZE_FILTER override
    config['pipeline']['batch_size_filter'].
    """
    for key, value in os.environ.items():
        if not key.startswith(prefix):
            continue
        config_key = key[len(prefix):].lower()
        parts = config_key.split("__")
        target = config
        for part in parts[:-1]:
            if part not in target:
                target[part] = {}
            target = target[part]
        env_val = value
        # Try type coercion
        if env_val.isdigit():
            env_val = int(env_val)
        elif env_val.replace(".", "", 1).isdigit():
            env_val = float(env_val)
        elif env_val.lower() in ("true", "false"):
            env_val = env_val.lower() == "true"
        target[parts[-1]] = env_val
    return config


def load_config(config_path: str | Path | None = None) -> Dict[str, Any]:
    """Load and return the full configuration dict.

    Args:
        config_path: Optional explicit path. Auto-discovered if None.

    Returns:
        Configuration dictionary with env-var overrides applied.
    """
    if config_path is None:
        config_path = _find_config()
    else:
        config_path = Path(config_path)

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    config = _override_from_env(config)
    return config
