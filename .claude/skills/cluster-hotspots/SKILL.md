---
name: cluster-hotspots
description: Group extracted articles into thematic hotspot clusters using
  TF-IDF vectorization and DBSCAN clustering, validated by Claude.
argument-hint: <date_str>
model: haiku
---

# Cluster News into Hotspots

Group AI-related articles into thematic hotspot clusters based on content
similarity. Use scikit-learn TF-IDF + DBSCAN for initial clustering, then
Claude validation for cluster quality and metadata refinement.

## Steps
1. Load extracted articles from `data/extracted/extracted_news_<date_str>.json`
2. Build document vectors using TF-IDF on title + keywords + technologies
3. Run DBSCAN clustering with cosine distance metric
   - eps=0.5, min_samples=2 (configurable)
   - Outlier articles assigned to nearest cluster
4. Build hotspot metadata for each cluster:
   - Generate title from top keywords
   - Determine primary/secondary categories
   - Calculate impact scores, source diversity
   - Identify geographic focus
5. Claude validates cluster quality using `prompts/cluster.txt`
   - Single Claude call with all cluster summaries (anti-dump: clusters are
     already aggregated, not raw articles)
6. Filter clusters below min_cluster_size
7. Sort by total_impact_score, limit to max_hotspots (5)
8. Save to `data/clustered/clusters_<date_str>.json`

## Validation
- Each cluster must have >= 2 articles
- Maximum 5 hotspots in output
- Each hotspot must have representative URLs
