---
name: visualize
description: Generate all report charts — category distribution, sentiment
  pie, source coverage bar, word cloud, and trend radar.
argument-hint: <date_str>
model: haiku
---

# Generate Visualizations

Generate all charts and visualizations for the daily report. This stage
is pure Python (no Claude calls) — all data is already structured.

## Steps
1. Load extracted articles from `data/extracted/extracted_news_<date_str>.json`
2. Load trends from `data/trends/trends_<date_str>.json`
3. Generate charts:
   - **Category Distribution**: Stacked bar chart of article categories
   - **Sentiment Analysis**: Pie chart of sentiment distribution
   - **Source Coverage**: Horizontal bar chart of articles per source
   - **Keyword Word Cloud**: Combined Chinese-English word cloud
   - **Trend Radar**: Polar radar chart of trend confidence
4. Save all charts to `output/charts/` as PNG files (150 DPI)
5. Return list of generated chart paths for report embedding

## Configuration
- Font: SimHei for Chinese, DejaVu Sans for English
- DPI: 150 (configurable in config.yaml)
- Figure size: [12, 8] (configurable)
- Color palette: viridis (configurable)
