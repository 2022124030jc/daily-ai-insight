"""Chinese + English combined word cloud generation."""

import logging
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

logger = logging.getLogger("ai_insight")


def generate_wordcloud(
    articles: List[Dict[str, Any]],
    output_path: Path,
    date_str: str,
    width: int = 1200,
    height: int = 600,
) -> Path:
    """Generate a combined word cloud from article keywords, technologies, and titles.

    Args:
        articles: List of extracted articles with keywords
        output_path: Output PNG path
        date_str: Date string for the title
        width: Image width
        height: Image height

    Returns:
        Path to the generated image
    """
    from wordcloud import WordCloud

    # Collect all keywords
    all_words = []
    for article in articles:
        all_words.extend(article.get("keywords", []))
        all_words.extend(article.get("ai_technologies", []))
        # Add title words (weighted less by only adding text once)
        title = article.get("title", "")
        # Split title into words (simple space-based for now)
        all_words.extend(title.split())

    if not all_words:
        logger.warning("No keywords for word cloud")
        return output_path

    # Build frequency dict
    word_freq = Counter(all_words)

    # Generate word cloud
    try:
        wc = WordCloud(
            width=width,
            height=height,
            background_color="white",
            max_words=100,
            collocations=False,
        )
        wc.generate_from_frequencies(word_freq)

        wc.to_file(str(output_path))
        logger.info(f"  Word cloud: {output_path} ({len(word_freq)} unique words)")
    except Exception as e:
        logger.warning(f"Word cloud generation failed: {e}")
        # Create empty placeholder
        from PIL import Image
        img = Image.new("RGB", (width, height), color="white")
        img.save(output_path)

    return output_path
