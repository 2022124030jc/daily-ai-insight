"""Trend analysis — rule-based pre-analysis for trend judgment stage."""

import logging
from collections import Counter
from typing import Any, Dict, List

logger = logging.getLogger("ai_insight")


def compute_category_distribution(articles: List[Dict[str, Any]]) -> Dict[str, int]:
    """Compute distribution of article categories."""
    counter = Counter()
    for article in articles:
        for cat in article.get("categories", []):
            counter[cat] += 1
    return dict(counter)


def compute_sentiment_distribution(articles: List[Dict[str, Any]]) -> Dict[str, int]:
    """Compute distribution of article sentiments."""
    counter = Counter()
    for article in articles:
        sent = article.get("sentiment")
        if sent:
            counter[sent] += 1
        else:
            counter["unknown"] += 1
    return dict(counter)


def compute_impact_distribution(articles: List[Dict[str, Any]]) -> Dict[str, int]:
    """Compute distribution of impact levels."""
    counter = Counter()
    for article in articles:
        impact = article.get("impact_level")
        if impact:
            counter[impact] += 1
        else:
            counter["unknown"] += 1
    return dict(counter)


def compute_avg_scores(articles: List[Dict[str, Any]]) -> Dict[str, float]:
    """Compute average novelty, controversy, and actionability scores."""
    if not articles:
        return {"avg_novelty": 0, "avg_controversy": 0, "avg_actionability": 0}
    n = len(articles)
    return {
        "avg_novelty": round(sum(a.get("novelty_score", 0) for a in articles) / n, 3),
        "avg_controversy": round(sum(a.get("controversy_score", 0) for a in articles) / n, 3),
        "avg_actionability": round(sum(a.get("actionability_score", 0) for a in articles) / n, 3),
    }


def prepare_trend_context(
    clusters: List[Dict[str, Any]],
    analyses: List[Dict[str, Any]],
    articles: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Prepare the context data needed for trend judgment.

    This aggregates information across all pipeline stages into a
    concise summary suitable for trend analysis (Claude or rule-based).
    """
    return {
        "num_clusters": len(clusters),
        "num_articles": len(articles),
        "category_distribution": compute_category_distribution(articles),
        "sentiment_distribution": compute_sentiment_distribution(articles),
        "impact_distribution": compute_impact_distribution(articles),
        "score_averages": compute_avg_scores(articles),
        "cluster_summaries": [
            {
                "id": c.get("id"),
                "title": c.get("title"),
                "primary_category": c.get("primary_category"),
                "article_count": c.get("article_count"),
                "keywords": c.get("keywords", [])[:8],
            }
            for c in clusters
        ],
    }
