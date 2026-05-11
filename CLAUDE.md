# AI Public Opinion Analysis Daily Report System

## Project Purpose
Generate a daily AI public opinion analysis report from Chinese and English
news sources. The system extracts structured insights, clusters news into
hotspots, produces trend judgments, identifies risk/opportunity signals,
and compiles a polished Markdown report with visualizations.

## CRITICAL: Multi-Stage Pipeline Constraint

This is NOT a one-shot AI analysis system. The following rules are ABSOLUTE:

1. **NEVER analyze all raw data in a single prompt.** Each analysis task
   processes a bounded subset:
   - Stage 1 (Filter): max 5 articles per Claude call
   - Stage 2 (Extract): max 3 articles per Claude call
   - Stage 4 (Deep Analyze): 1 hotspot per Claude call
   - Stage 6 (Risk): max 3 articles per Claude call

2. **Each stage has a SINGLE, SPECIFIC task.** No prompt does multiple
   types of analysis. Prompt files are in `prompts/` directory.

3. **Intermediate data MUST be written to `data/<stage_name>/`** as JSON.
   Every stage output is human-readable and debuggable.

4. **Use skills from `.claude/skills/`** for each pipeline stage.
   Skills encapsulate the prompt, batch size, and validation rules.

## Architecture
```
Stage 0: Collect (Python only — RSS fetch + sample data fallback)
Stage 1: Filter (Rule-based pre-filter + Claude batch classification)
Stage 2: Extract (Regex pre-extraction + Claude structured extraction)
Stage 3: Cluster (TF-IDF + DBSCAN + Claude cluster validation)
Stage 4: Deep Analyze (Claude per-hotspot analysis)
Stage 5: Trend (Claude four-dimension trend judgment)
Stage 6: Risk (Pattern pre-detect + Claude risk/opportunity assessment)
Stage 7: Report (Jinja2 template + Claude narrative synthesis)
Stage 8: Visualize (Python only — matplotlib/wordcloud)
```

## Project Conventions
- File naming: `<stage_output>_YYYY-MM-DD.json`
- All dates in ISO 8601 format
- Chinese text in Simplified Chinese (zh-CN)
- Configuration in `config.yaml` (with `AI_INSIGHT_` env-var overrides)
- Python 3.10+, packages in `requirements.txt`
- Use jieba for Chinese tokenization, NOT external API calls

## Technology Stack
- **Deterministic tasks** (RSS fetch, keyword matching, TF-IDF, charts):
  Python with feedparser, jieba, scikit-learn, matplotlib
- **Subjective tasks** (sentiment, impact, analysis, narrative):
  Claude via skills and agents
- **Data models**: Pydantic v2 (`src/models/`)
- **Config**: YAML with env-var override (`config.yaml`)

## How to Use This Project

### Daily Report Generation
```bash
python scripts/run_daily.py --date 2026-05-11
```

### Invoke Individual Skills
```
/collect-news     → Fetch today's AI news
/filter-ai        → Filter AI relevance
/extract-insights → Extract structured data
/cluster-hotspots → Cluster into hotspots
/deep-analyze     → Deep analysis per hotspot
/judge-trends     → Assess trends
/assess-risks     → Risk/opportunity signals
/generate-report  → Compile final report
/visualize        → Generate charts
```

### Resume from a Failed Stage
```bash
python scripts/run_daily.py --date 2026-05-11 --stage 4
```

## Anti-One-Shot-Dump Enforcement

If asked to "analyze all the news" or "generate a report from raw data",
you MUST:
1. Reject the one-shot approach
2. Explain the multi-stage pipeline requirement
3. Guide the user to use individual skills or the orchestrator

The pipeline exists because:
- Each stage has bounded input → higher quality extraction
- Intermediate outputs are debuggable → faster iteration
- Separating concerns → each prompt is tuned for one task
- Batching prevents context overflow → handles 100+ articles
