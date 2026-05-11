"""Stage 3: Hotspot clustering — group extracted articles into thematic clusters."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from ..analysis.clusterer import build_hotspot_metadata, cluster_articles
from ..utils.config import load_config

logger = logging.getLogger("ai_insight")


def _load_extracted(date_str: str) -> Dict[str, Any]:
    """Load Stage 2 output."""
    path = Path(f"data/extracted/extracted_news_{date_str}.json")
    if not path.exists():
        raise FileNotFoundError(f"Stage 2 output not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_clusters(clusters: List[Dict[str, Any]], date_str: str) -> Path:
    """Save Stage 3 output."""
    output_dir = Path("data/clustered")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"clusters_{date_str}.json"

    result = {
        "date": date_str,
        "total_clusters": len(clusters),
        "clusters": clusters,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    logger.info(f"Stage 3 complete: {len(clusters)} clusters saved to {output_path}")
    return output_path


def cluster_news(date_str: str, config_path: str | None = None) -> Dict[str, Any]:
    """Stage 3 entry point: cluster extracted articles into hotspots.

    Strategy:
        1. Load extracted articles from Stage 2
        2. TF-IDF vectorize article texts
        3. DBSCAN clustering with cosine distance
        4. Build HotspotCluster metadata for each cluster
        5. In harness mode, Claude validates/refines cluster metadata

    Args:
        date_str: Date string YYYY-MM-DD
        config_path: Optional explicit config path

    Returns:
        Dict with clustering results
    """
    config = load_config(config_path)
    min_cluster_size = config.get("pipeline", {}).get("min_cluster_size", 2)
    max_hotspots = config.get("pipeline", {}).get("max_hotspots", 5)

    logger.info(f"Stage 3: Clustering articles for {date_str}")

    extracted_data = _load_extracted(date_str)
    articles = extracted_data.get("articles", [])

    if len(articles) < 2:
        logger.warning("Not enough articles to cluster")
        return _save_clusters([], date_str)

    # Cluster articles with quality guarantees (3-5 hotspots)
    min_hotspots = config.get("pipeline", {}).get("min_hotspots", 3)
    max_hotspots = config.get("pipeline", {}).get("max_hotspots", 5)
    clusters = cluster_articles(
        articles, eps=0.5, min_samples=min_cluster_size,
        min_clusters=min_hotspots, max_clusters=max_hotspots,
    )

    # Build hotspot metadata for each cluster
    hotspots: List[Dict[str, Any]] = []
    for cluster_id, indices in clusters.items():
        if len(indices) < min_cluster_size:
            logger.info(f"  Skipping cluster {cluster_id}: {len(indices)} articles < min {min_cluster_size}")
            continue

        hotspot = build_hotspot_metadata(indices, articles, cluster_id)
        hotspots.append(hotspot)

    # Sort by impact score descending
    hotspots.sort(key=lambda h: h["total_impact_score"], reverse=True)

    # Limit to max hotspots
    if len(hotspots) > max_hotspots:
        logger.info(f"  Truncating to top {max_hotspots} hotspots")
        hotspots = hotspots[:max_hotspots]

    return _save_clusters(hotspots, date_str)
