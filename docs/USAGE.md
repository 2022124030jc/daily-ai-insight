# Usage Guide / 使用指南

## Prerequisites

- Python 3.10+
- pip

## Installation

```bash
cd daily_AI_insight
pip install -r requirements.txt
```

## Quick Start

Generate a daily report in one command:

```bash
python scripts/run_daily.py --date 2026-05-11
```

Check output:
```bash
# Report
cat output/reports/daily_report_2026-05-11.md

# Charts
ls output/charts/
```

## Data Sources

The system fetches from 12 RSS sources by default:
- **Chinese**: 机器之心, 36氪, 虎嗅, 量子位, 雷锋网, 极客公园
- **English**: TechCrunch AI, The Verge AI, VentureBeat AI, MIT Tech Review AI, Ars Technica AI, ZDNet AI

If RSS sources are unavailable or return fewer than 10 articles, the system automatically falls back to 20 curated sample articles in `src/collector/sample_data.py`.

### Running with Sample Data Only

Edit `config.yaml` or set environment variable:
```bash
# Force sample data mode
export AI_INSIGHT_MIN_ARTICLES_TOTAL=999  # Unreachable threshold → always use samples
python scripts/run_daily.py
```

## Pipeline Stages

Run individual stages for debugging:

```bash
python -c "
import sys; sys.path.insert(0, 'src')
from src.pipeline.stage_0_collect import collect
collect('2026-05-11')
"
```

Resume from a failed stage:
```bash
python scripts/run_daily.py --date 2026-05-11 --stage 3
```

## Using Skills (Harness Mode)

Invoke individual skills via Claude Code:

```
/collect-news 2026-05-11
/filter-ai 2026-05-11
/extract-insights 2026-05-11
/cluster-hotspots 2026-05-11
/deep-analyze 2026-05-11
/judge-trends 2026-05-11
/assess-risks 2026-05-11
/generate-report 2026-05-11
/visualize 2026-05-11
```

## Configuration

### Pipeline Settings (`config.yaml`)

```yaml
pipeline:
  batch_size_filter: 5        # Stage 1: articles per Claude call
  batch_size_extract: 3       # Stage 2: articles per Claude call
  batch_size_analyze: 1       # Stage 4: hotspots per Claude call
  min_articles_total: 10      # Minimum articles required
  min_hotspots: 2             # Minimum hotspots to report
  max_hotspots: 5             # Maximum hotspots to show
```

### Environment Variable Overrides

All config values can be overridden via environment variables:
```bash
export AI_INSIGHT_PIPELINE_BATCH_SIZE_FILTER=10
export AI_INSIGHT_PIPELINE_MAX_HOTSPOTS=3
python scripts/run_daily.py
```

### Custom RSS Sources

Add sources to `config.yaml`:
```yaml
sources:
  chinese:
    - name: "Your Source"
      url: "https://example.com/rss"
      language: zh
```

## Output Structure

```
daily_AI_insight/
├── data/                          # Intermediate outputs
│   ├── raw/                       # Stage 0: Raw news
│   ├── filtered/                  # Stage 1: AI-relevance filtered
│   ├── extracted/                 # Stage 2: Structured extraction
│   ├── clustered/                 # Stage 3: Hotspot clusters
│   ├── analyzed/                  # Stage 4: Deep analysis
│   ├── trends/                    # Stage 5: Trend judgments
│   └── risks/                     # Stage 6: Risk assessments
├── output/
│   ├── reports/                   # Final Markdown reports
│   │   └── daily_report_2026-05-11.md
│   └── charts/                    # Visualization PNGs
│       ├── category_dist_2026-05-11.png
│       ├── sentiment_2026-05-11.png
│       ├── source_coverage_2026-05-11.png
│       ├── wordcloud_2026-05-11.png
│       └── trend_radar_2026-05-11.png
```

## Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_extractor.py -v

# With coverage
python -m pytest tests/ --cov=src --cov-report=html
```

## Troubleshooting

### "Missing stage output" error
Pipeline must run stages in order. Run the missing stage first:
```bash
python scripts/run_daily.py --date 2026-05-11 --stage <N>
```

### "No module named 'jieba'" or other imports
```bash
pip install -r requirements.txt
```

### RSS sources not returning data
Many Chinese RSS feeds may be geo-restricted or rate-limited. The system automatically falls back to sample data. Check `data/raw/raw_news_YYYY-MM-DD.json` to see what was fetched.

### Charts show garbled Chinese characters
Install Chinese fonts on your system:
- Windows: SimHei should be available by default
- Linux: `apt install fonts-wqy-zenhei`
- Mac: Download SimHei or Microsoft YaHei

Or change the font in `config.yaml`:
```yaml
visualization:
  font_family_zh: "WenQuanYi Zen Hei"
```
