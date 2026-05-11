"""Hotspot clustering using TF-IDF vectorization and DBSCAN."""

import logging
from typing import Any, Dict, List

import numpy as np

logger = logging.getLogger("ai_insight")


def _build_text(items: List[Dict[str, Any]]) -> List[str]:
    """Build combined text representation for each article.

    Uses title + keywords + technologies + domains for cross-language clustering.
    """
    docs = []
    for item in items:
        parts = [
            item.get("title", ""),
            " ".join(item.get("keywords", [])),
            " ".join(item.get("ai_technologies", [])),
            " ".join(item.get("ai_domains", [])),
        ]
        docs.append(" ".join(parts))
    return docs


def _cluster_labels(vectors: np.ndarray, eps: float = 0.5, min_samples: int = 2) -> np.ndarray:
    """Run DBSCAN clustering and return labels.

    Outliers (label=-1) are assigned to nearest cluster in post-processing.
    """
    from sklearn.cluster import DBSCAN

    if len(vectors) < 2:
        return np.zeros(len(vectors), dtype=int)

    clustering = DBSCAN(eps=eps, min_samples=min_samples, metric="cosine").fit(vectors)
    labels = clustering.labels_

    # Assign outliers to nearest cluster
    outlier_mask = labels == -1
    if outlier_mask.any() and (labels >= 0).any():
        non_outlier_labels = labels[~outlier_mask]
        unique_labels = np.unique(non_outlier_labels)
        for idx in np.where(outlier_mask)[0]:
            # Find nearest non-outlier
            distances = []
            for j in range(len(vectors)):
                if not outlier_mask[j]:
                    dist = np.dot(vectors[idx], vectors[j]) / (
                        np.linalg.norm(vectors[idx]) * np.linalg.norm(vectors[j]) + 1e-8
                    )
                    distances.append((j, 1 - dist))
            if distances:
                nearest = min(distances, key=lambda x: x[1])
                labels[idx] = labels[nearest[0]]

    return labels


def _force_split_cluster(
    indices: List[int],
    vectors_dense: np.ndarray,
    items: List[Dict[str, Any]],
    target_n: int,
) -> List[List[int]]:
    """Force-split a large cluster into sub-clusters using AgglomerativeClustering.

    Uses keyword profiles to differentiate sub-themes within the cluster.
    """
    from sklearn.cluster import AgglomerativeClustering

    if len(indices) < target_n * 2:
        # Too few articles to split meaningfully
        return [indices]

    sub_vectors = vectors_dense[indices]
    n_clusters = min(target_n, len(indices) // 2)

    try:
        agg = AgglomerativeClustering(
            n_clusters=n_clusters, metric="cosine", linkage="average"
        ).fit(sub_vectors)
        sub_labels = agg.labels_
    except Exception:
        # Fallback: split evenly
        chunk = max(1, len(indices) // n_clusters)
        return [indices[i:i + chunk] for i in range(0, len(indices), chunk)]

    # Group by sub-label
    sub_clusters: Dict[int, List[int]] = {}
    for i, label in enumerate(sub_labels):
        label = int(label)
        if label not in sub_clusters:
            sub_clusters[label] = []
        sub_clusters[label].append(indices[i])

    # Merge tiny sub-clusters (< 2 articles) into nearest larger one
    result = []
    tiny = []
    for sub_indices in sub_clusters.values():
        if len(sub_indices) < 2:
            tiny.extend(sub_indices)
        else:
            result.append(sub_indices)

    if tiny and result:
        # Assign tiny to largest result cluster
        largest = max(result, key=len)
        largest.extend(tiny)
    elif tiny:
        result.append(tiny)

    return result


def cluster_articles(
    items: List[Dict[str, Any]],
    eps: float = 0.5,
    min_samples: int = 2,
    min_clusters: int = 3,
    max_clusters: int = 5,
) -> Dict[int, List[int]]:
    """Cluster articles by content similarity with quality guarantees.

    Strategy:
        1. Split by language, cluster each group independently
        2. If < min_clusters, force-split the largest cluster
        3. Cap at max_clusters (merge smallest clusters)

    Args:
        items: List of extracted article dicts
        eps: DBSCAN epsilon (cosine distance threshold)
        min_samples: DBSCAN min_samples
        min_clusters: Minimum number of clusters to produce
        max_clusters: Maximum number of clusters to keep

    Returns:
        Dict mapping cluster_id (0, 1, 2, ...) to list of article indices
    """
    from sklearn.feature_extraction.text import TfidfVectorizer

    if len(items) < 2:
        return {0: list(range(len(items)))}

    # Split by language for better within-language clustering
    zh_indices = [i for i, a in enumerate(items) if a.get("language") == "zh"]
    en_indices = [i for i, a in enumerate(items) if a.get("language") == "en"]

    all_clusters: Dict[int, List[int]] = {}
    next_id = 0

    for lang_indices, lang_label in [(zh_indices, "zh"), (en_indices, "en")]:
        if len(lang_indices) < 2:
            if lang_indices:
                all_clusters[next_id] = lang_indices
                next_id += 1
            continue

        lang_items = [items[i] for i in lang_indices]
        docs = _build_text(lang_items)

        try:
            vectorizer = TfidfVectorizer(max_features=800, ngram_range=(1, 2))
            vectors = vectorizer.fit_transform(docs)
            vectors_dense = vectors.toarray()
        except ValueError:
            logger.warning(f"TF-IDF failed for {lang_label}, using fallback")
            vectors_dense = np.random.rand(len(lang_items), 10)

        # Use lower eps for within-language clustering
        lang_eps = eps * 0.7
        labels = _cluster_labels(vectors_dense, eps=lang_eps, min_samples=min_samples)

        # Group by label
        for idx, label in enumerate(labels):
            label = int(label)
            global_idx = lang_indices[idx]
            mapped_id = next_id + max(0, label)
            if mapped_id not in all_clusters:
                all_clusters[mapped_id] = []
            all_clusters[mapped_id].append(global_idx)

        # Update next_id
        if all_clusters:
            next_id = max(all_clusters.keys()) + 1

    # ── Quality control: ensure 3-5 clusters ──
    cluster_list = list(all_clusters.values())
    cluster_list.sort(key=len, reverse=True)  # Largest first

    logger.info(
        f"Clustering: {len(cluster_list)} initial clusters from {len(items)} articles "
        f"(zh={len(zh_indices)}, en={len(en_indices)}, eps={eps})"
    )

    # Force-split if too few clusters
    while len(cluster_list) < min_clusters and cluster_list:
        largest = cluster_list[0]
        if len(largest) < min_clusters * 2:
            break  # Can't split further
        # Need vectors for the split — rebuild for all items
        all_docs = _build_text(items)
        try:
            vec = TfidfVectorizer(max_features=800, ngram_range=(1, 2))
            all_vec = vec.fit_transform(all_docs).toarray()
        except ValueError:
            all_vec = np.random.rand(len(items), 10)
        sub_clusters = _force_split_cluster(largest, all_vec, items, target_n=2)
        cluster_list = cluster_list[1:] + sub_clusters
        cluster_list.sort(key=len, reverse=True)
        logger.info(f"  Force-split largest cluster → now {len(cluster_list)} clusters")

    # Merge smallest clusters if over max
    while len(cluster_list) > max_clusters:
        cluster_list.sort(key=len)
        # Merge two smallest
        merged = cluster_list[0] + cluster_list[1]
        cluster_list = [merged] + cluster_list[2:]
        logger.info(f"  Merged smallest clusters → now {len(cluster_list)} clusters")

    # Rebuild dict with clean IDs
    result: Dict[int, List[int]] = {}
    for cid, indices in enumerate(cluster_list):
        result[cid] = indices

    logger.info(f"  Final: {len(result)} clusters")
    for cid, indices in result.items():
        logger.info(f"    Cluster {cid}: {len(indices)} articles")

    return result


def build_hotspot_metadata(
    cluster_indices: List[int],
    articles: List[Dict[str, Any]],
    cluster_id: int,
) -> Dict[str, Any]:
    """Build metadata for a hotspot cluster from its articles.

    Args:
        cluster_indices: Indices of articles in this cluster
        articles: Full article list
        cluster_id: Cluster identifier

    Returns:
        Hotspot metadata dict ready for serialization
    """
    cluster_articles = [articles[i] for i in cluster_indices]

    # Collect all keywords, categories, etc.
    all_keywords: List[str] = []
    all_categories: List[str] = []
    all_sources = set()
    all_urls = []
    impact_total = 0.0
    publish_times = []

    for article in cluster_articles:
        all_keywords.extend(article.get("keywords", []))
        all_categories.extend(article.get("categories", []))
        all_sources.add(article.get("source_name", ""))
        all_urls.append(article.get("source_url", ""))
        # Estimate impact from keyword count + entity count
        impact = (
            len(article.get("keywords", [])) * 0.1
            + len(article.get("entities", [])) * 0.2
            + len(article.get("ai_technologies", [])) * 0.15
        )
        impact_total += min(impact, 1.0)
        # Parse publish time
        pt = article.get("publish_time", "")
        if pt:
            publish_times.append(pt)

    # Determine primary category by frequency
    from collections import Counter

    cat_counter = Counter(all_categories)
    primary_cat = cat_counter.most_common(1)[0][0] if cat_counter else "technology"
    secondary = [c for c, _ in cat_counter.most_common(3)[1:] if c != primary_cat]

    # Top keywords by frequency (case-normalized)
    _GENERIC_KWS = {"ai", "artificial intelligence", "人工智能", "new", "news", "the", "a", "an",
                     "is", "are", "was", "were", "be", "been", "being", "have", "has", "had",
                     "do", "does", "did", "will", "would", "could", "should", "may", "might",
                     "can", "shall", "this", "that", "these", "those", "it", "its", "they",
                     "them", "their", "we", "us", "our", "you", "your", "he", "she", "him",
                     "her", "and", "or", "but", "not", "no", "yes", "for", "with", "from",
                     "about", "into", "through", "during", "before", "after", "above", "below"}
    kw_counter: Counter = Counter()
    for kw in all_keywords:
        kw_lower = kw.lower().strip()
        if kw_lower and kw_lower not in _GENERIC_KWS and len(kw_lower) > 1:
            kw_counter[kw_lower] += 1

    top_keywords = [kw for kw, _ in kw_counter.most_common(10)]

    # Build title: meaningful top keywords or category-based fallback
    meaningful_kws = [kw for kw, _ in kw_counter.most_common(5)]
    if meaningful_kws:
        cat_name = {"technology": "技术", "application": "应用", "policy": "政策",
                     "investment": "投资", "research": "研究", "ethics": "伦理"}
        cat_label = cat_name.get(primary_cat, "")
        title_words = f"{cat_label}热点: {'、'.join(meaningful_kws[:3])}" if cat_label else "、".join(meaningful_kws[:3])
    else:
        title_words = "AI综合热点"

    return {
        "id": f"hotspot-{cluster_id:02d}",
        "title": title_words,
        "subtitle": f"覆盖{len(cluster_articles)}篇文章，涉及{len(all_sources)}个来源",
        "articles": [a["id"] for a in cluster_articles],
        "article_count": len(cluster_articles),
        "total_impact_score": round(impact_total, 2),
        "primary_category": primary_cat,
        "secondary_categories": secondary,
        "keywords": top_keywords,
        "timeline_start": min(publish_times) if publish_times else "",
        "timeline_end": max(publish_times) if publish_times else "",
        "geographic_focus": "Global",
        "source_diversity": len(all_sources),
        "representative_urls": all_urls[:3],
    }
