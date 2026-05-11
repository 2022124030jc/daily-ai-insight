"""Stage 4: Deep analysis of hotspot clusters.

Each hotspot is analyzed independently (one Claude call per hotspot = anti-dump).
In standalone mode, this stage produces template-based analysis as a baseline.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from ..utils.config import load_config

logger = logging.getLogger("ai_insight")


def _load_clusters(date_str: str) -> Dict[str, Any]:
    """Load Stage 3 output."""
    path = Path(f"data/clustered/clusters_{date_str}.json")
    if not path.exists():
        raise FileNotFoundError(f"Stage 3 output not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_extracted(date_str: str) -> Dict[str, Any]:
    """Load Stage 2 output for article details."""
    path = Path(f"data/extracted/extracted_news_{date_str}.json")
    if not path.exists():
        raise FileNotFoundError(f"Stage 2 output not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _build_article_index(articles: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Build id -> article index for quick lookup."""
    return {a["id"]: a for a in articles}


_CATEGORY_NAMES_ZH = {
    "technology": "技术", "application": "应用", "policy": "政策",
    "investment": "投资", "research": "研究", "ethics": "伦理",
}


def _template_analysis(
    hotspot: Dict[str, Any],
    articles: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Generate data-driven analysis from available structured data.

    Synthesizes article metadata (titles, entities, sentiment, categories,
    technologies) into a coherent analysis. In harness mode this is
    replaced by richer Claude-generated analysis via Skill.
    """
    titles = [a.get("title", "") for a in articles]
    sources = list(set(a.get("source_name", "") for a in articles))
    keywords = hotspot.get("keywords", [])[:8]
    primary_cat = hotspot.get("primary_category", "technology")
    cat_name = _CATEGORY_NAMES_ZH.get(primary_cat, primary_cat)

    # Collect entities across articles
    entity_counts: dict = {}
    for a in articles:
        for e in a.get("entities", []):
            name = e.get("name", "")
            if name:
                entity_counts[name] = entity_counts.get(name, 0) + 1
    top_entities = sorted(entity_counts.items(), key=lambda x: -x[1])[:5]

    # Collect technologies
    tech_set = set()
    for a in articles:
        for t in a.get("ai_technologies", []):
            tech_set.add(t)
    top_techs = list(tech_set)[:5]

    # Sentiment distribution
    from collections import Counter
    sent_dist = Counter(a.get("sentiment") or "neutral" for a in articles)
    dominant_sent = sent_dist.most_common(1)[0][0] if sent_dist else "neutral"
    sent_label = {"positive": "正面", "negative": "负面", "neutral": "中性", "mixed": "混合"}.get(
        dominant_sent, dominant_sent
    )

    # Source diversity
    source_list = sorted(sources)

    # Build background
    entity_str = "、".join(e for e, _ in top_entities) if top_entities else "多个行业参与者"
    background = (
        f"本热点由{len(articles)}篇报道构成，覆盖{len(sources)}个来源，"
        f"聚焦{cat_name}领域。核心关键词包括{'、'.join(keywords)}。"
        f"该事件涉及{entity_str}等重要实体，"
        f"报道整体呈{sent_label}倾向。"
    )

    # Key developments (top titles deduplicated)
    key_devs = titles[:5]

    # Stakeholder analysis
    if top_entities:
        stakeholder_parts = []
        for name, cnt in top_entities:
            if cnt >= len(articles) * 0.3:
                stakeholder_parts.append(f"{name}被高频提及（{cnt}次），是事件核心参与者")
            else:
                stakeholder_parts.append(f"{name}被提及{cnt}次")
        stakeholder_analysis = "；".join(stakeholder_parts) + "。"
    else:
        stakeholder_analysis = f"涉及{len(sources)}家媒体/机构的多角度报道，覆盖{', '.join(source_list[:5])}等来源。"

    # Impact analysis based on scores
    avg_impact = sum(a.get("impact_level", "low") == "high" for a in articles) / max(len(articles), 1)
    impact_high = avg_impact > 0.3
    impact_analysis = (
        f"该事件属于{cat_name}领域，涉及{len(articles)}篇报道。"
        f"{'高影响等级文章占比较高，表明行业对此高度关注。' if impact_high else '事件影响范围较广，值得持续跟踪。'}"
        f"主要技术方向包括{'、'.join(top_techs) if top_techs else 'AI应用'}，"
        f"来源覆盖{'广泛' if len(sources) >= 3 else '集中'}（{len(sources)}个独立来源）。"
    )

    # Consensus based on sentiment agreement
    if sent_dist.get("positive", 0) > len(articles) * 0.6:
        expert_consensus = "多数报道持正面态度，认为该方向具有积极意义和发展前景。"
    elif sent_dist.get("negative", 0) > len(articles) * 0.6:
        expert_consensus = "多数报道持谨慎/负面态度，担忧潜在风险和不确定性。"
    else:
        expert_consensus = "报道态度多元，不同来源对事件影响判断存在差异，建议综合多方信息评估。"

    # Debate from sentiment diversity
    if sent_dist.get("positive", 0) > 0 and sent_dist.get("negative", 0) > 0:
        expert_debate = "正反观点并存：部分报道强调机遇与突破，另有报道关注风险和挑战。"
    elif len(sent_dist) >= 2:
        expert_debate = f"报道情绪以{sent_label}为主，但也存在其他声音，观点有一定分化。"
    else:
        expert_debate = "当前报道观点较为一致，尚未出现显著争议。建议持续关注后续讨论。"

    # Outlook
    outlook = (
        f"基于{len(articles)}篇报道的综合判断，该{cat_name}领域热点"
        f"{'具有持续发酵潜力，' if len(sources) >= 3 else '值得关注，'}"
        f"建议跟踪{'、'.join(top_techs[:3]) if top_techs else 'AI应用'}等关键技术的发展动态。"
    )

    return {
        "hotspot_id": hotspot["id"],
        "background": background,
        "key_developments": key_devs,
        "stakeholder_analysis": stakeholder_analysis,
        "impact_analysis": impact_analysis,
        "related_historical_events": [],
        "expert_consensus": expert_consensus,
        "expert_debate": expert_debate,
        "outlook": outlook,
    }


def _save_analyses(analyses: List[Dict[str, Any]], date_str: str) -> Path:
    """Save Stage 4 output."""
    output_dir = Path("data/analyzed")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"analysis_{date_str}.json"

    result = {
        "date": date_str,
        "total_analyses": len(analyses),
        "analyses": analyses,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    logger.info(f"Stage 4 complete: {len(analyses)} analyses saved to {output_path}")
    return output_path


def analyze_hotspots(date_str: str, config_path: str | None = None) -> Dict[str, Any]:
    """Stage 4 entry point: deep analysis of hotspot clusters.

    Strategy:
        1. Load clusters from Stage 3
        2. Load extracted articles from Stage 2
        3. For each hotspot: compile article details, generate analysis
        4. In harness mode: one Claude call per hotspot (anti-dump)

    Args:
        date_str: Date string YYYY-MM-DD
        config_path: Optional explicit config path

    Returns:
        Dict with analysis results
    """
    config = load_config(config_path)
    logger.info(f"Stage 4: Deep analyzing hotspots for {date_str}")

    cluster_data = _load_clusters(date_str)
    clusters = cluster_data.get("clusters", [])

    if not clusters:
        logger.warning("No clusters to analyze")
        return _save_analyses([], date_str)

    extracted_data = _load_extracted(date_str)
    article_index = _build_article_index(extracted_data.get("articles", []))

    analyses: List[Dict[str, Any]] = []
    for hotspot in clusters:
        article_ids = hotspot.get("articles", [])
        cluster_articles = [
            article_index[aid] for aid in article_ids if aid in article_index
        ]

        if not cluster_articles:
            logger.warning(f"No articles found for hotspot {hotspot['id']}")
            continue

        logger.info(
            f"  Analyzing hotspot '{hotspot.get('title', hotspot['id'])}' "
            f"({len(cluster_articles)} articles)"
        )

        analysis = _template_analysis(hotspot, cluster_articles)
        analyses.append(analysis)

    return _save_analyses(analyses, date_str)
