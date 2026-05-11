"""Structured extraction — regex + keyword pre-extraction for Stage 2."""

import logging
from typing import Any, Dict, List

from .nlp_utils import extract_keywords

logger = logging.getLogger("ai_insight")

# Pre-compiled regex patterns for Chinese entity extraction
_CN_COMPANY_PATTERNS = [
    r"(?:公司|科技|集团|实验室)(?:[：:]\s*)?([^\s，。；、]{2,20})",
    r"([^\s，。；、]{2,20})(?:公司|科技|集团|实验室)",
]

# Known entity patterns
_KNOWN_TECH_COMPANIES = [
    "OpenAI", "Google", "DeepMind", "Microsoft", "Meta", "Apple", "Amazon",
    "NVIDIA", "Intel", "AMD", "Tesla", "Anthropic", "Stability AI",
    "Midjourney", "Hugging Face", "Cohere", "Adept", "Inflection",
    "百度", "阿里巴巴", "腾讯", "字节跳动", "华为", "商汤", "旷视",
    "科大讯飞", "寒武纪", "地平线", "深度求索", "月之暗面", "智谱AI",
    "百川智能", "零一万物", "Minimax", "出门问问", "云从科技",
    "小马智行", "文远知行", "Insilico Medicine",
]

_KNOWN_AI_TECHNOLOGIES = [
    "LLM", "Large Language Model", "GPT", "Transformer",
    "Diffusion Model", "GAN", "VAE", "Reinforcement Learning",
    "Computer Vision", "Natural Language Processing", "NLP",
    "Speech Recognition", "Text-to-Speech", "TTS",
    "Retrieval Augmented Generation", "RAG", "Vector Database",
    "Mixture of Experts", "MoE", "Fine-tuning", "RLHF",
    "Chain of Thought", "Prompt Engineering", "Agent",
    "具身智能", "自动驾驶", "人形机器人",
    "大语言模型", "大模型", "多模态", "生成式AI",
    "机器学习", "深度学习", "强化学习", "神经网络",
    "自然语言处理", "计算机视觉", "扩散模型",
    "检索增强生成", "提示工程", "智能体",
]

_KNOWN_AI_DOMAINS = [
    "Healthcare AI", "Autonomous Driving", "AI Chip",
    "AI Drug Discovery", "AI Education", "AI Coding",
    "AI Security", "AI Governance", "AI Art",
    "Robotics", "AI Agent", "AI for Science",
    "医疗AI", "自动驾驶", "AI芯片", "AI制药",
    "AI教育", "AI编程", "AI安全", "AI治理",
    "机器人", "AI agent", "AI for Science",
]


def pre_extract_entities(text: str, language: str) -> List[Dict[str, str]]:
    """Pre-extract known entities (companies, products, people) from text.

    This is a rule-based pre-extraction that runs before Claude extraction.
    Claude will validate and enrich these results.
    """
    entities: List[Dict[str, str]] = []
    seen = set()

    for company in _KNOWN_TECH_COMPANIES:
        if company in text and company not in seen:
            seen.add(company)
            # Classify Chinese vs non-Chinese companies
            is_chinese = any("一" <= c <= "鿿" for c in company)
            entities.append({
                "name": company,
                "type": "company",
                "role": "mentioned",
                "significance": "mentioned",
            })

    return entities


def pre_extract_technologies(text: str) -> List[str]:
    """Pre-extract known AI technologies from text."""
    found = []
    text_lower = text.lower()
    for tech in _KNOWN_AI_TECHNOLOGIES:
        if tech.lower() in text_lower:
            found.append(tech)
    return found


def pre_extract_domains(text: str) -> List[str]:
    """Pre-extract known AI application domains from text."""
    found = []
    text_lower = text.lower()
    for domain in _KNOWN_AI_DOMAINS:
        if domain.lower() in text_lower:
            found.append(domain)
    return found


# ── Sentiment keywords for standalone mode ──────────────────────────
_SENTIMENT_POSITIVE_ZH = [
    "突破", "创新", "领先", "融资", "上市", "增长", "开源", "发布",
    "合作", "投资", "进展", "提升", "超越", "首次", "第一", "最好",
    "获奖", "获批", "支持", "推动", "加速", "利好",
]
_SENTIMENT_NEGATIVE_ZH = [
    "风险", "失败", "裁员", "罚款", "禁止", "限制", "下滑", "下跌",
    "亏损", "争议", "诉讼", "调查", "漏洞", "攻击", "泄露", "造假",
    "违规", "警告", "衰退", "萎缩", "困境", "危机",
]
_SENTIMENT_POSITIVE_EN = [
    "breakthrough", "innovation", "funding", "launch", "release",
    "partnership", "growth", "advance", "milestone", "record",
    "approval", "open source", "outperform", "succeed",
]
_SENTIMENT_NEGATIVE_EN = [
    "risk", "fail", "ban", "layoff", "fine", "lawsuit", "crash",
    "breach", "vulnerability", "controversy", "decline", "threat",
    "warning", "penalty", "investigation", "recall",
]

_CATEGORY_KEYWORDS = {
    "technology": [
        "大模型", "LLM", "GPT", "Transformer", "算法", "架构",
        "训练", "推理", "芯片", "GPU", "参数", "神经网络",
        "model", "training", "inference", "parameter", "architecture",
    ],
    "application": [
        "应用", "落地", "产品", "发布", "推出", "上线", "部署",
        "product", "launch", "deploy", "rollout", "feature",
        "use case", "integration",
    ],
    "policy": [
        "政策", "监管", "法规", "政府", "立法", "合规", "国家",
        "regulation", "policy", "government", "law", "compliance",
        "EU", "European", "White House", "Congress",
    ],
    "investment": [
        "融资", "上市", "IPO", "投资", "估值", "收购", "美元",
        "funding", "invest", "valuation", "acquisition", "series",
        "billion", "million", "raise", "round",
    ],
    "research": [
        "论文", "研究", "实验", "学术", "基准", "数据集", "NeurIPS",
        "paper", "research", "benchmark", "dataset", "study",
        "published", "findings",
    ],
    "ethics": [
        "安全", "伦理", "偏见", "歧视", "隐私", "对齐", "责任",
        "safety", "bias", "ethics", "privacy", "alignment",
        "fairness", "responsible",
    ],
}


def _count_keyword_matches(text_lower: str, keywords: list[str]) -> int:
    return sum(1 for kw in keywords if kw.lower() in text_lower)


def guess_sentiment(text: str) -> str | None:
    """Heuristic sentiment detection from keyword counts (standalone mode)."""
    text_lower = text.lower()
    pos = _count_keyword_matches(text_lower, _SENTIMENT_POSITIVE_ZH + _SENTIMENT_POSITIVE_EN)
    neg = _count_keyword_matches(text_lower, _SENTIMENT_NEGATIVE_ZH + _SENTIMENT_NEGATIVE_EN)
    if pos > neg + 1:
        return "positive"
    elif neg > pos + 1:
        return "negative"
    elif pos > 0 and neg > 0:
        return "mixed"
    else:
        return "neutral"


def guess_categories(text: str) -> list[str]:
    """Heuristic category classification from keyword counts (standalone mode)."""
    text_lower = text.lower()
    scores = {}
    for cat, keywords in _CATEGORY_KEYWORDS.items():
        score = _count_keyword_matches(text_lower, keywords)
        if score > 0:
            scores[cat] = score
    if not scores:
        return ["technology"]
    threshold = max(scores.values()) * 0.5
    return [cat for cat, s in scores.items() if s >= threshold][:3]


def guess_impact_level(text: str) -> str:
    """Heuristic impact level based on keyword intensity (standalone mode)."""
    text_lower = text.lower()
    high_signals = [
        "突破", "首次", "重大", "里程碑", "发布", "上市",
        "breakthrough", "first", "landmark", "launch", "IPO",
        "GPT-5", "GPT-4", "billio",
    ]
    score = _count_keyword_matches(text_lower, high_signals)
    if score >= 3:
        return "high"
    elif score >= 1:
        return "medium"
    return "low"


def guess_scores(text: str) -> dict[str, float]:
    """Heuristic scoring for novelty/controversy/actionability (standalone mode)."""
    text_lower = text.lower()
    novelty_kw = ["突破", "首次", "第一", "首发", "新", "new", "first", "breakthrough", "novel", "launch"]
    controversy_kw = ["争议", "反对", "诉讼", "调查", "批评", "controversy", "lawsuit", "critic", "ban"]
    action_kw = ["融资", "上市", "发布", "开源", "推出", "funding", "launch", "release", "invest", "deploy"]

    novelty = min(0.9, _count_keyword_matches(text_lower, novelty_kw) * 0.2)
    controversy = min(0.9, _count_keyword_matches(text_lower, controversy_kw) * 0.25)
    actionability = min(0.9, _count_keyword_matches(text_lower, action_kw) * 0.15)
    return {
        "novelty_score": round(novelty, 2),
        "controversy_score": round(controversy, 2),
        "actionability_score": round(actionability, 2),
    }


def pre_extract_article(article: Dict[str, Any]) -> Dict[str, Any]:
    """Run all pre-extraction routines on a single article.

    This reduces Claude's workload by identifying obvious entities,
    technologies, and domains before the LLM extraction stage.
    """
    title = article.get("title", "")
    summary = article.get("summary", "")
    text = f"{title}\n{summary}"
    language = article.get("language", "en")

    article["pre_extracted_entities"] = pre_extract_entities(text, language)
    article["pre_extracted_technologies"] = pre_extract_technologies(text)
    article["pre_extracted_domains"] = pre_extract_domains(text)
    article["pre_extracted_keywords"] = extract_keywords(text, language, top_k=15)

    return article
