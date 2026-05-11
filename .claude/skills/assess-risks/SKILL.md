---
name: assess-risks
description: Identify risk signals and opportunity signals from AI news
  articles. Pattern-based pre-detection + Claude validation per article.
argument-hint: <date_str>
model: haiku
---

# Assess Risks and Opportunities

Identify risk and opportunity signals from the day's AI news articles.
Two-phase: pattern-based pre-detection followed by Claude validation.

## Steps
1. Load extracted articles from `data/extracted/extracted_news_<date_str>.json`
2. Run pattern-based pre-detection on each article:
   - Risk patterns: regulatory, competitive, technical, market, ethical
   - Opportunity patterns: tech_breakthrough, market_gap, policy_tailwind,
     investment_signal
3. Articles with pre-detected signals get Claude review using
   `prompts/risk_assessment.txt`
4. Process in batches of 3 articles (anti-dump)
5. Merge Claude-validated signals back into article data
6. Aggregate all signals across articles
7. Save to `data/risks/risks_<date_str>.json`

## Batch Processing (Anti-Dump)
- Pattern detection runs on ALL articles (pure Python regex)
- Only articles with pre-detected signals go to Claude
- Claude processes in batches of 3 max
- Each Claude call uses `prompts/risk_assessment.txt`
