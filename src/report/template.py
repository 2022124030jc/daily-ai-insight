"""Jinja2-based report template engine."""

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger("ai_insight")


def render_report(
    data: Dict[str, Any],
    template_dir: str = "templates",
    template_name: str = "report_template.md",
) -> str:
    """Render the daily report from structured data using Jinja2 template.

    Args:
        data: Aggregated report data dictionary
        template_dir: Directory containing Jinja2 templates
        template_name: Template filename

    Returns:
        Rendered Markdown report string
    """
    env = Environment(
        loader=FileSystemLoader(template_dir),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    template = env.get_template(template_name)
    return template.render(**data)


def _build_executive_summary(
    date_str: str,
    clusters: List[Dict[str, Any]],
    articles: List[Dict[str, Any]],
    trends: List[Dict[str, Any]],
    risk_alerts: List[Dict[str, Any]],
    opportunity_alerts: List[Dict[str, Any]],
) -> str:
    """Synthesize executive summary from pipeline data.

    Generates a bilingual summary covering: article volume, top hotspots,
    dominant sentiment, key trends, and notable alerts.
    """
    num_articles = len(articles)
    num_clusters = len(clusters)
    num_sources = len(set(a.get("source_name", "") for a in articles))

    # Dominant sentiment
    from collections import Counter as _Counter
    sent_dist = _Counter(a.get("sentiment") or "neutral" for a in articles)
    top_sent = sent_dist.most_common(1)[0][0] if sent_dist else "neutral"
    sent_zh = {"positive": "正面", "negative": "负面", "neutral": "中性", "mixed": "混合"}.get(top_sent, top_sent)

    # Top categories
    cat_dist: _Counter = _Counter()
    for a in articles:
        for c in a.get("categories", []):
            cat_dist[c] += 1
    top_cats = [c for c, _ in cat_dist.most_common(3)]

    # Top entities
    entity_dist: _Counter = _Counter()
    for a in articles:
        for e in a.get("entities", []):
            entity_dist[e.get("name", "")] += 1
    top_entities = [e for e, _ in entity_dist.most_common(3) if e]

    # Hotspot titles
    hotspot_titles = [h.get("title", "") for h in clusters[:3]]

    # Trend summary
    accelerating_dims = [t.get("dimension", "") for t in trends if t.get("direction") == "accelerating"]

    # Alert counts
    high_risks = [r for r in risk_alerts if r.get("severity") in ("critical", "high")]
    notable_opps = [o for o in opportunity_alerts if o.get("potential_scale") == "large"]

    # Build summary
    lines = [
        f"{date_str} AI舆情日报：今日共采集{num_articles}篇AI相关报道，"
        f"来自{num_sources}个来源，形成{num_clusters}个热点主题。",
        "",
        f"整体情绪偏{sent_zh}",
    ]

    if top_cats:
        cat_names = {"technology": "技术", "application": "应用", "policy": "政策",
                      "investment": "投资", "research": "研究", "ethics": "伦理"}
        cat_str = "、".join(cat_names.get(c, c) for c in top_cats[:2])
        lines.append(f"，主要覆盖{cat_str}领域。")
    else:
        lines.append("。")

    if hotspot_titles:
        lines.append(f"今日热点聚焦：{'；'.join(hotspot_titles[:2])}。")

    if top_entities:
        lines.append(f"重点实体：{'、'.join(top_entities)}。")

    if accelerating_dims:
        lines.append(f"趋势维度'{'、'.join(accelerating_dims)}'呈加速态势。")

    if high_risks:
        lines.append(f"注意：发现{len(high_risks)}条高风险信号，请关注详情。")
    elif notable_opps:
        lines.append(f"发现{len(notable_opps)}条重要机会信号，值得关注。")

    # English summary line
    lines.append("")
    lines.append(
        f"Daily AI Report for {date_str}: {num_articles} AI-related articles "
        f"from {num_sources} sources yielded {num_clusters} thematic hotspots. "
        f"Overall sentiment: {top_sent}."
    )

    return "\n".join(lines)


def build_report_data(
    date_str: str,
    clusters: List[Dict[str, Any]],
    analyses: List[Dict[str, Any]],
    trends: List[Dict[str, Any]],
    risk_assessments: List[Dict[str, Any]],
    articles: List[Dict[str, Any]],
    pipeline_stats: Dict[str, Any],
    chart_paths: List[Dict[str, str]],
) -> Dict[str, Any]:
    """Aggregate all pipeline outputs into a single template data dict.

    This is the final assembly step before rendering.
    """
    # Build hotspot lookup
    hotspot_map = {h["id"]: h for h in clusters}

    # Build analysis lookup
    analysis_map = {a["hotspot_id"]: a for a in analyses}

    # Build trends lookup
    trends_map = {}
    for t in trends:
        # Normalize dimension key
        dim = t.get("dimension", "unknown")
        trends_map[dim] = t

    # Build risk/opportunity alert lists (flatten + deduplicate by type+description)
    risk_alerts = []
    opportunity_alerts = []
    seen_risks = set()
    seen_opps = set()
    for assessment in risk_assessments:
        for risk in assessment.get("risk_signals", []):
            key = (risk.get("type", ""), risk.get("description", ""))
            if key not in seen_risks:
                seen_risks.add(key)
                risk_alerts.append(risk)
        for opp in assessment.get("opportunity_signals", []):
            key = (opp.get("type", ""), opp.get("description", ""))
            if key not in seen_opps:
                seen_opps.add(key)
                opportunity_alerts.append(opp)

    # Build top 10 article summaries for listing
    article_list = []
    for a in articles[:10]:
        summary = (a.get("summary") or "")[:150]
        article_list.append({
            "title": a.get("title", ""),
            "url": a.get("source_url", ""),
            "source": a.get("source_name", ""),
            "published": (a.get("publish_time") or "")[:10],
            "summary": summary,
            "sentiment": a.get("sentiment") or "neutral",
        })

    # Source coverage
    from collections import Counter
    source_counter = Counter(a.get("source_name", "") for a in articles)
    source_coverage = dict(source_counter.most_common())

    # Hotspot count
    total_hotspots = len(clusters)

    total_ai_related = len(articles)

    # Load raw count for accurate total (articles here are already filtered to AI-related)
    import json
    raw_path = Path(f"data/raw/raw_news_{date_str}.json")
    if raw_path.exists():
        with open(raw_path, "r", encoding="utf-8") as f:
            raw_data = json.load(f)
        total_fetched = raw_data.get("total_count", total_ai_related)
    else:
        total_fetched = total_ai_related

    # Compute pipeline duration from stage times (total_duration is set after Stage 7)
    stages_dict = pipeline_stats.get("stages", {})
    stage_durations = [s.get("duration_seconds", 0) for s in stages_dict.values()]
    duration = round(sum(stage_durations), 1) if stage_durations else pipeline_stats.get("total_duration", 0)

    # ── Build executive summary from available data ──
    exec_summary = _build_executive_summary(
        date_str, clusters, articles, trends, risk_alerts, opportunity_alerts
    )

    return {
        "report_date": date_str,
        "generated_at": datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+08:00"),
        "executive_summary": exec_summary,
        "hotspots": [
            {
                "id": h.get("id"),
                "title": h.get("title", ""),
                "article_count": h.get("article_count", 0),
                "source_diversity": h.get("source_diversity", 0),
                "total_impact_score": h.get("total_impact_score", 0),
                "primary_category": h.get("primary_category", ""),
                "geographic_focus": h.get("geographic_focus", "Global"),
                "keywords": h.get("keywords", []),
                "representative_urls": h.get("representative_urls", []),
            }
            for h in clusters
        ],
        "deep_analyses": analysis_map,
        "trends": trends_map,
        "trend_emoji": {
            "accelerating": "🚀", "steady": "📊", "decelerating": "📉", "emerging": "🌱",
        },
        "sentiment_emoji": {"positive": "🟢", "negative": "🔴", "neutral": "⚪", "mixed": "🟡"},
        "sev_emoji": {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"},
        "risk_alerts": risk_alerts,
        "opportunity_alerts": opportunity_alerts,
        "article_list": article_list,
        "total_articles_fetched": total_fetched,
        "total_ai_related": total_ai_related,
        "total_hotspots": total_hotspots,
        "source_count": len(source_coverage),
        "source_coverage": source_coverage,
        "pipeline_duration_seconds": duration,
        "chart_paths": chart_paths,
    }
