---
name: judge-trends
description: Assess AI trends across four dimensions (technology, application,
  policy, investment) based on the day's aggregated evidence.
argument-hint: <date_str>
model: sonnet
---

# Judge AI Trends

Assess AI industry trends across four dimensions based on the day's evidence.
Uses aggregated data from prior stages (not raw articles — the aggregation
was already done, so this is one Claude call).

## Steps
1. Load clusters from `data/clustered/clusters_<date_str>.json`
2. Load analyses from `data/analyzed/analysis_<date_str>.json`
3. Load articles from `data/extracted/extracted_news_<date_str>.json`
4. Compute aggregated statistics:
   - Category distribution, sentiment distribution, impact distribution
   - Average novelty/controversy/actionability scores
   - Cluster summaries (title, category, article count, keywords)
5. Send AGGREGATED context to Claude with `prompts/trend_judgment.txt`
   - Single Claude call — the input is already aggregated summaries
6. For each dimension (technology, application, policy, investment):
   - Determine direction (accelerating/steady/decelerating/emerging)
   - Assign confidence score (0.0-1.0)
   - Identify evidence and counter-evidence
   - List key drivers and barriers
   - Provide 30-day and 90-day forecasts
7. Save to `data/trends/trends_<date_str>.json`

## Anti-Dump Compliance
- Claude receives AGGREGATED statistics and summaries, not raw articles
- This is a meta-analysis, not article-level analysis
