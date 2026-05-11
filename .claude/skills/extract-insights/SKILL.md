---
name: extract-insights
description: Extract structured data from AI-related articles — entities,
  technologies, sentiment, impact scoring. Use when processing filtered
  news items to extract structured fields matching the NewsItem schema.
argument-hint: <date_str>
model: sonnet
---

# Extract Structured Insights

Transform filtered AI news articles into structured data matching the
NewsItem Pydantic model. Two-phase: regex/keyword pre-extraction followed
by Claude validation and enrichment.

## Steps
1. Load filtered articles from `data/filtered/filtered_news_<date_str>.json`
2. Filter to only is_ai_related=true articles
3. Run pre-extraction on each article:
   - Known entity detection (companies, products from extractor.py)
   - AI technology keyword matching
   - AI domain classification
   - jieba keyword extraction
4. Send articles to Claude for structured extraction using `prompts/extract.txt`
5. Process in batches of 3 articles per Claude call (anti-dump)
6. Extract per article: entities, ai_technologies, ai_domains, keywords,
   sentiment, impact_level, categories, novelty_score, controversy_score,
   actionability_score
7. Validate output against `src/models/news_item.py` NewsItem schema
8. Save to `data/extracted/extracted_news_<date_str>.json`

## Batch Processing (Anti-Dump)
- Pre-extraction runs on ALL articles first (pure Python, no Claude)
- Claude extraction in batches of 3 max
- Each Claude call uses `prompts/extract.txt`
