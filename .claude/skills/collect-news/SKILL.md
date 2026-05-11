---
name: collect-news
description: Fetch AI-related news from configured RSS sources. Falls back to
  curated sample data if RSS sources are unavailable. Use this as the first
  stage of the daily AI insight pipeline.
argument-hint: <date_str>
model: haiku
---

# Collect AI News

Read `config.yaml` for source configuration. Fetch from all configured RSS
sources using `src/collector/rss_fetcher.py`. If RSS returns fewer than the
minimum threshold (10 articles), automatically supplement with curated sample
data from `src/collector/sample_data.py`.

## Steps
1. Load config from `config.yaml`
2. Iterate over all sources in config.sources
3. Fetch RSS feed for each source with 30s timeout
4. Parse entries: extract title, summary, URL, publish time
5. Deduplicate by title similarity (>85% match = duplicate)
6. Save to `data/raw/raw_news_<date_str>.json`

## Validation
- Ensure minimum 10 articles collected
- Verify all articles have: id, title, summary, source_name, language
- If RSS fails entirely, use sample data exclusively
