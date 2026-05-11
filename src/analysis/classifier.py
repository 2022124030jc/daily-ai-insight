"""AI relevance classifier — rule-based pre-filter and Claude batch classification."""

import logging
import re
from typing import Any, Dict, List, Set

logger = logging.getLogger("ai_insight")


def _build_keyword_set(keywords: List[str]) -> Set[str]:
    """Build a normalized keyword set for fast matching."""
    return {kw.lower().strip() for kw in keywords}


def rule_based_filter(
    article: Dict[str, Any],
    zh_keywords: List[str],
    en_keywords: List[str],
) -> tuple[bool, float, str]:
    """Check if an article is AI-related using keyword matching.

    Returns:
        (is_ai_related, confidence_score, reason)
    """
    title = (article.get("title") or "").lower()
    summary = (article.get("summary") or "").lower()
    text = f"{title} {summary}"
    language = article.get("language", "en")

    keywords = zh_keywords if language == "zh" else en_keywords
    matched: List[str] = []

    for kw in keywords:
        kw_lower = kw.lower()
        if kw_lower in text:
            matched.append(kw)

    if not matched:
        return False, 0.0, "No AI keywords matched"

    # Strong signal: keyword in title
    title_match = any(kw.lower() in title for kw in matched)
    match_count = len(matched)
    unique_matches = len(set(matched))

    # Scoring heuristics
    if title_match and unique_matches >= 3:
        return True, 0.9, f"Strong match: {unique_matches} keywords in title+body (first: {matched[0]})"
    elif title_match:
        return True, 0.75, f"Title match: '{matched[0]}' in title"
    elif unique_matches >= 3:
        return True, 0.7, f"Multiple matches: {unique_matches} keywords (first: {matched[0]})"
    elif unique_matches == 2:
        return True, 0.55, f"Two keyword matches: {matched[0]}, {matched[1]}"
    else:
        # Single match — borderline, should be confirmed by Claude
        return True, 0.4, f"Single match: '{matched[0]}' (borderline, needs review)"

    return False, 0.0, ""


def classify_batch_rule(
    articles: List[Dict[str, Any]],
    zh_keywords: List[str],
    en_keywords: List[str],
    high_confidence_threshold: float = 0.7,
) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Classify a batch of articles using rule-based matching.

    Articles with high confidence (>threshold) are directly classified.
    Borderline articles (0.3-0.7) with is_ai_related=True are returned
    separately for Claude review.

    Returns:
        (confident_results, borderline_articles)
    """
    confident: List[Dict[str, Any]] = []
    borderline: List[Dict[str, Any]] = []

    for article in articles:
        is_ai, score, reason = rule_based_filter(
            article, zh_keywords, en_keywords
        )

        article["is_ai_related"] = is_ai
        article["ai_relevance_score"] = score
        article["relevance_reason"] = reason

        if is_ai and score < high_confidence_threshold:
            borderline.append(article)
        else:
            confident.append(article)

    return confident, borderline
