"""Stage 5: Trend judgment across four dimensions."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from ..analysis.trend_analyzer import prepare_trend_context
from ..utils.config import load_config

logger = logging.getLogger("ai_insight")


def _load_clusters(date_str: str) -> Dict[str, Any]:
    path = Path(f"data/clustered/clusters_{date_str}.json")
    if not path.exists():
        raise FileNotFoundError(f"Stage 3 output not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_analyses(date_str: str) -> Dict[str, Any]:
    path = Path(f"data/analyzed/analysis_{date_str}.json")
    if not path.exists():
        raise FileNotFoundError(f"Stage 4 output not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_extracted(date_str: str) -> Dict[str, Any]:
    path = Path(f"data/extracted/extracted_news_{date_str}.json")
    if not path.exists():
        raise FileNotFoundError(f"Stage 2 output not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _derive_trend(dim: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """Derive a trend judgment for one dimension from available data."""
    articles_count = context.get("num_articles", 0)
    cat_dist = context.get("category_distribution", {})
    sent_dist = context.get("sentiment_distribution", {})
    scores = context.get("score_averages", {})
    clusters = context.get("cluster_summaries", [])

    # How many articles belong to this dimension's category?
    dim_count = cat_dist.get(dim, 0)
    dim_ratio = dim_count / max(articles_count, 1)

    # Direction from data
    if dim_ratio > 0.3 and scores.get("avg_novelty", 0) > 0.3:
        direction = "accelerating"
    elif dim_ratio > 0.15:
        direction = "steady"
    elif dim_ratio > 0:
        direction = "emerging"
    else:
        direction = "steady"

    # Confidence based on data volume and consensus
    pos_count = sent_dist.get("positive", 0)
    neg_count = sent_dist.get("negative", 0)
    sentiment_consensus = abs(pos_count - neg_count) / max(articles_count, 1)
    confidence = round(min(0.8, 0.3 + dim_ratio + sentiment_consensus), 2)

    # Relevant clusters for this dimension
    dim_clusters = [c for c in clusters if c.get("primary_category") == dim]
    if not dim_clusters:
        dim_clusters = clusters[:2]  # Fallback to any clusters

    # Key drivers from cluster keywords (filter generics)
    _generic = {"ai", "artificial intelligence", "人工智能", "new", "code", "coding",
                 "the", "a", "an", "and", "or", "for", "with", "this", "that"}
    drivers = []
    for c in dim_clusters[:2]:
        for kw in c.get("keywords", [])[:5]:
            if kw.lower() not in _generic and kw not in drivers:
                drivers.append(kw)
            if len(drivers) >= 3:
                break
    if not drivers:
        drivers = [f"来自{articles_count}篇AI文章的聚合证据"]

    # Barriers
    barriers = []
    if neg_count > pos_count:
        barriers.append(f"负面情绪占比偏高（{neg_count}/{articles_count}），需关注风险因素")
    if dim_ratio < 0.1:
        barriers.append(f"该维度相关报道较少，信息充分性不足")
    if not barriers:
        barriers.append("当前未见显著阻力，但需持续监测政策与竞争态势变化")

    # Forecasts
    dim_names = {"technology": "技术", "application": "应用", "policy": "政策", "investment": "投资"}
    dim_name = dim_names.get(dim, dim)

    pos_ratio = pos_count / max(articles_count, 1)
    if direction == "accelerating":
        forecast_30d = f"预计{dim_name}领域在未来30天内将持续活跃，相关动态密集发布。"
    elif direction == "emerging":
        forecast_30d = f"{dim_name}领域处于萌芽期，30天内可能有更多信号出现，建议密切关注。"
    else:
        forecast_30d = f"{dim_name}领域预计保持稳态发展，30天内无显著波动预期。"

    if pos_ratio > 0.5:
        forecast_90d = f"90天维度看，{dim_name}领域利好信号明显，有望形成持续性趋势。"
    elif dim_ratio > 0.2:
        forecast_90d = f"90天维度看，{dim_name}领域具备中期发展潜力，建议持续跟踪。"
    else:
        forecast_90d = f"90天维度看，{dim_name}领域趋势尚不明朗，需更多数据支撑判断。"

    return {
        "dimension": dim,
        "direction": direction,
        "confidence": confidence,
        "evidence": [c.get("title", "") for c in dim_clusters[:2]],
        "counter_evidence": [],
        "key_drivers": drivers,
        "key_barriers": barriers,
        "forecast_30d": forecast_30d,
        "forecast_90d": forecast_90d,
    }


def _template_trends(context: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generate data-driven trend judgments from available structured data.

    In harness mode, richer judgments are produced by Claude via Skill."""
    dims = ["technology", "application", "policy", "investment"]
    return [_derive_trend(dim, context) for dim in dims]


def _save_trends(trends: List[Dict[str, Any]], date_str: str) -> Path:
    output_dir = Path("data/trends")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"trends_{date_str}.json"

    result = {"date": date_str, "total_dimensions": len(trends), "trends": trends}

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    logger.info(f"Stage 5 complete: {len(trends)} trend dimensions saved to {output_path}")
    return output_path


def judge_trends(date_str: str, config_path: str | None = None) -> Dict[str, Any]:
    """Stage 5 entry point: assess trends across four dimensions.

    Strategy:
        1. Load clusters, analyses, articles from prior stages
        2. Aggregate evidence across dimensions
        3. In standalone mode: template-based baseline
        4. In harness mode: Claude judges each dimension with structured prompt

    Args:
        date_str: Date string YYYY-MM-DD
        config_path: Optional explicit config path

    Returns:
        Dict with trend judgment results
    """
    config = load_config(config_path)
    logger.info(f"Stage 5: Judging trends for {date_str}")

    clusters_data = _load_clusters(date_str)
    analyses_data = _load_analyses(date_str)
    extracted_data = _load_extracted(date_str)

    context = prepare_trend_context(
        clusters_data.get("clusters", []),
        analyses_data.get("analyses", []),
        extracted_data.get("articles", []),
    )

    trends = _template_trends(context)
    return _save_trends(trends, date_str)
