"""Risk and opportunity assessment — pattern-based pre-detection."""

import logging
import re
from typing import Any, Dict, List

logger = logging.getLogger("ai_insight")

# Patterns that suggest risk in article text (word-boundary-aware)
_RISK_PATTERNS = [
    (r"(?:监管|审查|调查|罚款|禁止|限制|合规)", "regulatory"),
    (r"\b(?:regulat(?:ion|ory)|ban(?:ned|s?)|fine[d]?|restrict(?:ion)?s?)\b", "regulatory"),
    (r"(?:竞争|挑战|超越|替代)", "competitive"),
    (r"\b(?:compet(?:ition|itor|e)s?|rivals?|overtake|disrupt(?:ion)?)\b", "competitive"),
    (r"(?:漏洞|攻击|泄露|故障|幻觉)", "technical"),
    (r"\b(?:vulnerab(?:le|ility)|security|breach(?:es)?|fail(?:ure|ed)?s?|hallucinat(?:e|ion)s?)\b", "technical"),
    (r"\b(?:bias(?:es)?|bug|bug[s]?)\b", "technical"),
    (r"(?:裁员|缩减|下跌|萎缩)", "market"),
    (r"\b(?:layoff|decline|shrink|downturn|market\ pressure)\b", "market"),
    (r"(?:偏见|歧视|伦理|隐私|失业|取代)", "ethical"),
    (r"\b(?:ethic(?:al|s)?|discriminat(?:e|ion)|privacy|job\ (?:loss|displace|replace))\b", "ethical"),
]

_OPPORTUNITY_PATTERNS = [
    (r"(?:突破|创新|首次|首发|第一)", "tech_breakthrough"),
    (r"\b(?:breakthrough|first|milestone|landmark|novel)\b", "tech_breakthrough"),
    (r"(?:蓝海|空白|机会|未满足)", "market_gap"),
    (r"\b(?:unmet|gap|opportunity|white\ space|underserved)\b", "market_gap"),
    (r"(?:政策|支持|补贴|鼓励|开放)", "policy_tailwind"),
    (r"\b(?:government|policy\ support|subsid(?:y|ies)|incentive|deregulat(?:e|ion))\b", "policy_tailwind"),
    (r"(?:融资|上市|收购|投资)", "investment_signal"),
    (r"\b(?:funding|IPO|acquisition|invest(?:ment|or)?s?|valuation)\b", "investment_signal"),
]


_RISK_DESCRIPTIONS = {
    "regulatory": "检测到监管/合规相关关键词，可能存在政策风险",
    "competitive": "检测到竞争相关关键词，需关注市场竞争态势",
    "technical": "检测到技术风险相关关键词，需关注安全隐患或技术缺陷",
    "market": "检测到市场风险相关关键词，需关注行业下行信号",
    "ethical": "检测到伦理/隐私相关关键词，需关注社会责任风险",
}

_OPPORTUNITY_DESCRIPTIONS = {
    "tech_breakthrough": "检测到技术突破信号，可能代表行业新方向",
    "market_gap": "检测到市场空白/机会信号，可能存在未满足需求",
    "policy_tailwind": "检测到政策利好关键词，监管环境可能改善",
    "investment_signal": "检测到投融资信号，资本流向值得关注",
}

# Minimum meaningful unique matches needed to generate a signal
_MIN_UNIQUE_MATCHES = 2


def _extract_unique_matches(pattern: str, text: str) -> list[str]:
    """Extract unique, non-overlapping matches from text."""
    raw = re.findall(pattern, text, re.IGNORECASE)
    seen = set()
    unique = []
    for m in raw:
        m_clean = m.strip().lower()
        if m_clean not in seen and len(m_clean) > 1:
            seen.add(m_clean)
            unique.append(m)
    return unique


def pre_detect_risks(text: str) -> List[Dict[str, str]]:
    """Pattern-based risk signal pre-detection with quality filtering."""
    signals = []
    seen_types = set()

    for pattern, risk_type in _RISK_PATTERNS:
        if risk_type in seen_types:
            continue
        matches = _extract_unique_matches(pattern, text)
        if len(matches) >= _MIN_UNIQUE_MATCHES:
            signals.append({
                "type": risk_type,
                "description": _RISK_DESCRIPTIONS.get(risk_type, f"Risk signal: {risk_type}"),
                "severity": "medium",
                "probability": "medium",
                "affected_entities": [],
            })
            seen_types.add(risk_type)

    return signals


def pre_detect_opportunities(text: str) -> List[Dict[str, str]]:
    """Pattern-based opportunity signal pre-detection with quality filtering."""
    signals = []
    seen_types = set()

    for pattern, opp_type in _OPPORTUNITY_PATTERNS:
        if opp_type in seen_types:
            continue
        matches = _extract_unique_matches(pattern, text)
        if len(matches) >= _MIN_UNIQUE_MATCHES:
            signals.append({
                "type": opp_type,
                "description": _OPPORTUNITY_DESCRIPTIONS.get(opp_type, f"Opportunity signal: {opp_type}"),
                "potential_scale": "medium",
                "time_horizon": "medium_term",
                "related_entities": [],
            })
            seen_types.add(opp_type)

    return signals


def assess_article(article: Dict[str, Any]) -> Dict[str, Any]:
    """Pre-assess risk and opportunity signals for a single article."""
    title = article.get("title", "")
    summary = article.get("summary", "")
    text = f"{title}\n{summary}"

    return {
        "article_id": article["id"],
        "risk_signals": pre_detect_risks(text),
        "opportunity_signals": pre_detect_opportunities(text),
    }
