---
name: deep-analyze
description: Produce in-depth analysis for each hotspot cluster — background,
  stakeholder impact, outlook. ONE hotspot per Claude call (anti-dump).
argument-hint: <date_str>
model: sonnet
---

# Deep Analyze Hotspots

Produce in-depth analytical content for each hotspot cluster. This is the
most analysis-intensive stage — each hotspot gets its own Claude call to
ensure depth and quality.

## Steps
1. Load clusters from `data/clustered/clusters_<date_str>.json`
2. Load extracted articles from `data/extracted/extracted_news_<date_str>.json`
3. For EACH hotspot (one at a time):
   a. Collect all articles belonging to this hotspot
   b. Send to Claude with `prompts/deep_analysis.txt`
   c. Claude produces: background, key_developments, stakeholder_analysis,
      impact_analysis, related_historical_events, expert_consensus,
      expert_debate, outlook
4. Validate each analysis has all required fields
5. Save all analyses to `data/analyzed/analysis_<date_str>.json`

## Anti-Dump Enforcement
- ONE hotspot per Claude call (3-5 calls total for a typical day)
- Each Claude call receives only articles belonging to that hotspot
- Each call uses `prompts/deep_analysis.txt`

## Quality Standards
- Background: 200-300 words with concrete context
- Impact analysis: 200-300 words with specific implications
- Outlook: 100-150 words forward-looking, grounded in the data
