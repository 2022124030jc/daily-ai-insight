"""Chart generation using matplotlib for AI daily reports."""

import logging
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

logger = logging.getLogger("ai_insight")


def _setup_matplotlib():
    """Configure matplotlib with CJK font support."""
    import matplotlib
    matplotlib.use("Agg")  # Non-interactive backend
    import matplotlib.pyplot as plt

    # Try to set Chinese font
    try:
        plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
        plt.rcParams["axes.unicode_minus"] = False
    except Exception:
        pass

    return plt


_CATEGORY_LABELS = {
    "technology": "技术/Technology",
    "application": "应用/Application",
    "policy": "政策/Policy",
    "investment": "投资/Investment",
    "research": "研究/Research",
    "ethics": "伦理/Ethics",
}

_CATEGORY_COLORS = {
    "technology": "#3498db",
    "application": "#2ecc71",
    "policy": "#e74c3c",
    "investment": "#f39c12",
    "research": "#9b59b6",
    "ethics": "#1abc9c",
}


def category_bar_chart(articles: List[Dict[str, Any]], output_path: Path, date_str: str) -> Path:
    """Generate stacked bar chart showing category distribution."""
    plt = _setup_matplotlib()

    # Collect category data from articles
    cat_counter: Counter = Counter()
    for article in articles:
        cats = article.get("categories", [])
        if cats:
            for cat in cats:
                cat_counter[cat] += 1
        else:
            # Fallback: derive from ai_domains or technologies
            domains = article.get("ai_domains", [])
            if domains:
                for d in domains[:2]:
                    cat_counter["application"] += 1
            else:
                cat_counter["technology"] += 1

    # Use display labels
    display_cats = [_CATEGORY_LABELS.get(c, c) for c in cat_counter]
    counts = list(cat_counter.values())
    colors = [_CATEGORY_COLORS.get(c, "#95a5a6") for c in cat_counter]

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.bar(range(len(display_cats)), counts, color=colors, edgecolor="white", linewidth=0.5)

    # Add value labels on top of bars
    for i, (bar, count) in enumerate(zip(bars, counts)):
        ax.text(
            bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
            str(count), ha="center", va="bottom", fontweight="bold", fontsize=11,
        )

    ax.set_xticks(range(len(display_cats)))
    ax.set_xticklabels(display_cats, fontsize=10)
    ax.set_title(f"AI新闻类别分布 — {date_str}", fontsize=14, fontweight="bold")
    ax.set_ylabel("文章数量 / Articles", fontsize=12)
    ax.set_ylim(0, max(counts) * 1.2 if counts else 10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"  Category bar chart: {output_path}")
    return output_path


_SENTIMENT_LABELS = {
    "positive": "正面/Positive",
    "negative": "负面/Negative",
    "neutral": "中性/Neutral",
    "mixed": "混合/Mixed",
}


def sentiment_pie_chart(articles: List[Dict[str, Any]], output_path: Path, date_str: str) -> Path:
    """Generate pie chart showing sentiment distribution."""
    plt = _setup_matplotlib()

    sent_counter: Counter = Counter()
    for article in articles:
        sent = article.get("sentiment")
        if sent is None or sent == "":
            sent = "neutral"
        sent_counter[sent] += 1

    labels = [_SENTIMENT_LABELS.get(l, l) for l in sent_counter]
    sizes = list(sent_counter.values())
    color_map = {
        "positive": "#2ecc71", "negative": "#e74c3c",
        "neutral": "#bdc3c7", "mixed": "#f39c12",
    }
    colors = [color_map.get(l, "#95a5a6") for l in sent_counter]
    explode = [0.05 if l == "正面/Positive" else 0 for l in labels]

    fig, ax = plt.subplots(figsize=(8, 8))
    wedges, texts, autotexts = ax.pie(
        sizes, labels=labels, autopct="%1.1f%%", colors=colors,
        startangle=90, pctdistance=0.82, explode=explode,
    )
    for autotext in autotexts:
        autotext.set_fontweight("bold")
        autotext.set_fontsize(10)
    for text in texts:
        text.set_fontsize(11)

    ax.set_title(f"情感分布 — {date_str}", fontsize=14, fontweight="bold")

    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"  Sentiment pie chart: {output_path}")
    return output_path


def source_coverage_bar(articles: List[Dict[str, Any]], output_path: Path, date_str: str) -> Path:
    """Generate horizontal bar chart showing articles per source."""
    plt = _setup_matplotlib()

    src_counter = Counter(a.get("source_name", "") for a in articles if a.get("source_name"))
    sources = [s for s, _ in src_counter.most_common(15)]
    counts = [src_counter[s] for s in sources]

    fig, ax = plt.subplots(figsize=(10, max(5, len(sources) * 0.45)))
    y_pos = range(len(sources))
    bars = ax.barh(y_pos, counts, color="#3498db", edgecolor="white", height=0.7)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(sources, fontsize=10)
    ax.invert_yaxis()

    # Add value labels at end of bars
    for i, count in enumerate(counts):
        ax.text(count + 0.3, i, str(count), va="center", fontweight="bold", fontsize=10)

    ax.set_title(f"各来源文章数 — {date_str}", fontsize=14, fontweight="bold")
    ax.set_xlabel("文章数量 / Articles", fontsize=12)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"  Source coverage chart: {output_path}")
    return output_path


_TREND_LABELS = {
    "technology": "技术/Technology",
    "application": "应用/Application",
    "policy": "政策/Policy",
    "investment": "投资/Investment",
}


def trend_radar_chart(trends: List[Dict[str, Any]], output_path: Path, date_str: str) -> Path:
    """Generate radar chart showing trend confidence across 4 dimensions."""
    plt = _setup_matplotlib()
    import numpy as np

    if not trends:
        logger.warning("No trend data for radar chart")
        return output_path

    dimensions = [_TREND_LABELS.get(t.get("dimension", ""), t.get("dimension", "")) for t in trends]
    values = [t.get("confidence", 0.5) for t in trends]

    # Add first element to close the radar
    N = len(dimensions)
    angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
    values_plot = values + values[:1]
    angles_plot = angles + angles[:1]

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw={"projection": "polar"})
    ax.fill(angles_plot, values_plot, alpha=0.25, color="#3498db")
    ax.plot(angles_plot, values_plot, "o-", color="#3498db", linewidth=2, markersize=8)

    ax.set_xticks(angles)
    ax.set_xticklabels(dimensions, fontsize=12)
    ax.set_ylim(0, 1)
    ax.set_yticks([0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0.25", "0.50", "0.75", "1.00"], fontsize=8)
    ax.set_title(f"趋势置信度雷达 — {date_str}", fontsize=14, fontweight="bold", pad=20)

    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"  Trend radar chart: {output_path}")
    return output_path
