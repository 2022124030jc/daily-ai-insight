"""Chinese NLP utilities using jieba tokenization."""

import logging
import re
from typing import List, Set

logger = logging.getLogger("ai_insight")


# Punctuation pattern for Chinese and English
_PUNCT_PATTERN = re.compile(r"[，。！？、；：""''（）《》【】\s,.!?;:\"\'\(\)\[\]{}]+")


def tokenize_zh(text: str) -> List[str]:
    """Tokenize Chinese text using jieba, filtering stopwords and punctuation."""
    try:
        import jieba
    except ImportError:
        logger.warning("jieba not installed, falling back to character-level split")
        return list(text)

    tokens = jieba.cut(text)
    words = []
    for token in tokens:
        token = token.strip()
        if len(token) < 2:
            continue
        if _PUNCT_PATTERN.fullmatch(token):
            continue
        words.append(token)
    return words


def extract_keywords_zh(
    text: str, top_k: int = 10, existing_set: Set[str] | None = None
) -> List[str]:
    """Extract Chinese keywords using jieba TF-IDF.

    Args:
        text: Input Chinese text
        top_k: Number of keywords to return
        existing_set: Optional set of known AI keywords to boost matching

    Returns:
        List of extracted keyword strings
    """
    try:
        import jieba.analyse
    except ImportError:
        return []

    keywords = jieba.analyse.extract_tags(text, topK=top_k, withWeight=False)
    return keywords


def extract_keywords_en(text: str, top_k: int = 10) -> List[str]:
    """Extract English keywords using simple TF-based approach.

    A full implementation would use sklearn's TfidfVectorizer,
    but for pre-extraction we use a lightweight approach.
    """
    # Split into words, filter short words and common stopwords
    stopwords = {
        "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "can", "shall", "to", "of", "in", "for",
        "on", "with", "at", "by", "from", "as", "into", "through", "during",
        "before", "after", "above", "below", "between", "and", "but", "or",
        "nor", "not", "so", "yet", "both", "either", "neither", "each", "every",
        "all", "any", "few", "more", "most", "other", "some", "such", "no",
        "only", "own", "same", "than", "too", "very", "just", "because",
        "about", "this", "that", "these", "those", "it", "its", "he", "she",
        "they", "them", "their", "we", "us", "our", "you", "your",
    }

    words = re.findall(r"[a-zA-Z]{2,}", text.lower())
    word_counts: dict = {}
    for word in words:
        if word in stopwords:
            continue
        word_counts[word] = word_counts.get(word, 0) + 1

    sorted_words = sorted(word_counts.items(), key=lambda x: x[1], reverse=True)
    return [word for word, _ in sorted_words[:top_k]]


def extract_keywords(text: str, language: str, top_k: int = 10) -> List[str]:
    """Dispatch to language-appropriate keyword extraction."""
    if language == "zh":
        return extract_keywords_zh(text, top_k)
    else:
        return extract_keywords_en(text, top_k)
