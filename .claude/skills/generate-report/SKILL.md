---
name: generate-report
description: Compile all pipeline outputs into a polished bilingual Markdown
  daily report with Jinja2 templating and Claude narrative synthesis.
argument-hint: <date_str>
model: sonnet
---

# Generate Daily Report

Compile all pipeline stage outputs into a polished, bilingual Markdown
daily report. Uses Jinja2 templates for structure and Claude for narrative
polish.

## Steps
1. Load all stage outputs:
   - `data/clustered/clusters_<date_str>.json`
   - `data/analyzed/analysis_<date_str>.json`
   - `data/trends/trends_<date_str>.json`
   - `data/risks/risks_<date_str>.json`
   - `data/extracted/extracted_news_<date_str>.json`
2. Build unified report data dictionary
3. Claude generates executive summary and narrative transitions
   using `prompts/report_synthesis.txt` (receives AGGREGATED data only)
4. Render via Jinja2 template: `templates/report_template.md`
5. Write to `output/reports/daily_report_<date_str>.md`

## Report Structure
- Bilingual header with date and metadata
- Executive Summary (Claude-generated, 150 words)
- Top Hotspots (3-5) with deep analysis
- Trend Dashboard (4 dimensions, table + detail)
- Risk & Opportunity Alerts
- Data Summary with source coverage
- Visualization references

## Anti-Dump Compliance
- Claude receives AGGREGATED summaries from all stages
- Claude produces executive summary and narrative transitions only
- Jinja2 handles structural rendering (not Claude)
