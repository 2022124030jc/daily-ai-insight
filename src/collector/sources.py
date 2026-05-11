"""RSS source definitions loaded from config.yaml."""

from typing import Any, Dict, List


def get_sources(config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Return a flat list of all configured RSS sources with language tags."""
    sources: List[Dict[str, Any]] = []
    for lang_group in ("chinese", "english"):
        for src in config.get("sources", {}).get(lang_group, []):
            sources.append({**src, "lang_group": lang_group})
    return sources
