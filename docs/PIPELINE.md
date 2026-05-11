# Pipeline Documentation / 管线流程文档

## Overview

The pipeline has 9 stages (0-8), each reading from the previous stage's output and writing its own results. This ensures:
- Each stage is independently debuggable
- Failed stages can be resumed without re-running previous stages
- Output quality can be inspected at every step

## Quick Start

```bash
# Full pipeline run
python scripts/run_daily.py --date 2026-05-11

# Resume from Stage 3 after fixing an issue
python scripts/run_daily.py --date 2026-05-11 --stage 3
```

## Stage Details

### Stage 0: Collect (Pure Python)

**Purpose**: Fetch raw AI news from configured sources.

**Input**: `config.yaml` (source list)

**Process**:
1. Iterate over configured RSS sources (12 sources: 6 Chinese + 6 English)
2. Fetch each feed with `feedparser`, 30s timeout
3. Parse entries: extract title, summary, URL, publish time
4. Deduplicate by title similarity (SequenceMatcher, 85% threshold)
5. If RSS returns < 10 articles, supplement with 20 curated sample articles

**Output**: `data/raw/raw_news_YYYY-MM-DD.json`
```json
{
  "date": "2026-05-11",
  "total_count": 20,
  "source": "rss",
  "articles": [{id, title, summary, source_name, language, ...}]
}
```

**Validation**:
- Minimum 10 articles collected
- All articles have: id, title, summary, source_name, language
- IDs are unique

---

### Stage 1: Filter (Rule-based + Claude)

**Purpose**: Classify articles as AI-related or not.

**Input**: `data/raw/raw_news_YYYY-MM-DD.json`

**Process**:
1. **Rule-based pre-filter**: Keyword matching against 36 Chinese + 29 English AI keywords
   - Title match + 3+ keyword matches → high confidence (>0.7)
   - Single keyword match → borderline (0.3-0.7)
2. **Claude batch classification** (harness mode): Borderline articles sent in batches of 5
   - Uses `prompts/filter.txt`
3. Sort by relevance score descending

**Output**: `data/filtered/filtered_news_YYYY-MM-DD.json`

**Anti-Dump**: Claude processes max 5 articles per call, only for borderline cases

---

### Stage 2: Extract (Regex + Claude)

**Purpose**: Extract structured fields from AI-related articles.

**Input**: `data/filtered/filtered_news_YYYY-MM-DD.json`

**Process**:
1. **Pre-extraction** (Python only):
   - Known entity detection (60+ companies/products from extractor.py)
   - AI technology keyword matching (25+ technologies)
   - AI domain classification (20+ domains)
   - jieba keyword extraction (top 15 per article)
2. **Claude structured extraction** (harness mode): Batches of 3 articles
   - Uses `prompts/extract.txt`
   - Extracts: entities, sentiment, impact_level, categories, scores

**Output**: `data/extracted/extracted_news_YYYY-MM-DD.json`

**Anti-Dump**: Pre-extraction on all articles (no Claude), then Claude in batches of 3

---

### Stage 3: Cluster (TF-IDF + DBSCAN + Claude)

**Purpose**: Group articles into thematic hotspot clusters.

**Input**: `data/extracted/extracted_news_YYYY-MM-DD.json`

**Process**:
1. Build document vectors: TF-IDF on title + keywords + technologies + domains
2. DBSCAN clustering: cosine distance, eps=0.5, min_samples=2
3. Outlier articles assigned to nearest cluster
4. Build hotspot metadata: title from top keywords, categories, impact scores
5. **Claude cluster validation** (harness mode): Single call with all cluster summaries
   - Uses `prompts/cluster.txt`

**Output**: `data/clustered/clusters_YYYY-MM-DD.json`

**Anti-Dump**: Claude receives aggregated cluster summaries, not raw articles

---

### Stage 4: Deep Analyze (Claude, one per hotspot)

**Purpose**: Produce in-depth analysis for each hotspot.

**Input**: `data/clustered/clusters_YYYY-MM-DD.json` + `data/extracted/extracted_news_YYYY-MM-DD.json`

**Process**:
1. For EACH hotspot (one at a time):
   - Collect all articles belonging to this hotspot
   - Send to Claude with `prompts/deep_analysis.txt`
   - Produce: background, key_developments, stakeholder_analysis, impact_analysis, expert_consensus, expert_debate, outlook

**Output**: `data/analyzed/analysis_YYYY-MM-DD.json`

**Anti-Dump**: ONE hotspot per Claude call (3-5 calls for a typical day)

---

### Stage 5: Trend Judgment (Claude, single call)

**Purpose**: Assess AI trends across 4 dimensions.

**Input**: Aggregated statistics from Stages 2, 3, 4

**Process**:
1. Compute aggregated statistics from extracted articles
2. Single Claude call with `prompts/trend_judgment.txt`
3. For each dimension (technology, application, policy, investment): direction, confidence, evidence, drivers, barriers, forecasts

**Output**: `data/trends/trends_YYYY-MM-DD.json`

**Anti-Dump**: Claude receives aggregated statistics, not individual articles

---

### Stage 6: Risk/Opportunity (Pattern + Claude)

**Purpose**: Identify risk and opportunity signals.

**Input**: `data/extracted/extracted_news_YYYY-MM-DD.json`

**Process**:
1. **Pattern pre-detection** (Python): Regex patterns for 5 risk types + 4 opportunity types
2. **Claude validation** (harness mode): Articles with pre-detected signals in batches of 3
   - Uses `prompts/risk_assessment.txt`

**Output**: `data/risks/risks_YYYY-MM-DD.json`

**Anti-Dump**: Claude processes only articles with pre-detected signals, batches of 3

---

### Stage 7: Report Compilation (Jinja2 + Claude)

**Purpose**: Assemble all outputs into a polished report.

**Input**: All stage outputs (clusters, analyses, trends, risks, articles)

**Process**:
1. Load all stage outputs
2. Build unified report data dictionary
3. **Claude narrative synthesis** (harness mode): Executive summary + transitions
   - Uses `prompts/report_synthesis.txt` (receives aggregated data only)
4. Jinja2 renders final Markdown: `templates/report_template.md`

**Output**: `output/reports/daily_report_YYYY-MM-DD.md`

---

### Stage 8: Visualization (Pure Python)

**Purpose**: Generate all charts.

**Input**: `data/extracted/extracted_news_YYYY-MM-DD.json` + `data/trends/trends_YYYY-MM-DD.json`

**Process**:
1. Category distribution bar chart
2. Sentiment pie chart
3. Source coverage horizontal bar chart
4. Keyword word cloud (Chinese + English)
5. Trend confidence radar chart

**Output**: `output/charts/*.png` (5 charts)

## Error Handling

- Each stage writes output atomically (full file write, not append)
- Failed stages report error to orchestrator
- Orchestrator can resume from any stage: `--stage N`
- Intermediate outputs preserved for debugging
