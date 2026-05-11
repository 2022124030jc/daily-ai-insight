# System Architecture / 系统架构

## Overview

The Daily AI Insight Engine is a multi-stage pipeline that transforms raw AI news into a structured daily report with visualizations. It follows a **hybrid architecture**: deterministic tasks (data fetching, keyword matching, chart rendering) are handled by Python, while subjective analysis (sentiment, impact assessment, narrative writing) is powered by Claude via the Harness Engineering framework.

## Design Principles

1. **Stage-separated pipeline**: Each stage has a single responsibility with bounded input/output
2. **Anti-one-shot-dump**: No stage processes all raw data at once — batch sizes are strictly enforced
3. **Intermediate serialization**: Every stage writes debuggable JSON to disk
4. **Separation of concerns**: Python for computation, Claude for analysis, Jinja2 for rendering
5. **Offline-first**: System runs fully with sample data, no external API dependencies required at runtime

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    ORCHESTRATOR (run_daily.py)                │
│  Config → Stage Sequence → Timing → Error Handling → Resume   │
└─────────────────────────────────────────────────────────────┘
        │                                              ▲
        ▼                                              │
┌──────────────────────────────────────────────────────┴───────┐
│                      DATA PIPELINE                            │
│                                                               │
│  Stage 0        Stage 1        Stage 2        Stage 3        │
│  ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐    │
│  │ COLLECT │──▶│ FILTER  │──▶│ EXTRACT │──▶│CLUSTER  │    │
│  │ RSS +   │   │ Rule +  │   │ Regex + │   │TF-IDF + │    │
│  │ Sample  │   │ Claude  │   │ Claude  │   │ DBSCAN  │    │
│  └─────────┘   └─────────┘   └─────────┘   └─────────┘    │
│       │              │              │              │         │
│  raw_*.json   filtered_*.json  extracted_*.json  clusters_*.json│
│                                                               │
│  Stage 4        Stage 5        Stage 6        Stage 7        │
│  ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐    │
│  │ ANALYZE │──▶│ TREND   │──▶│  RISK   │──▶│ REPORT  │    │
│  │ 1 per   │   │ 4 dims  │   │ Pattern │   │Jinja2+  │    │
│  │ hotspot │   │Claude   │   │+ Claude │   │Claude   │    │
│  └─────────┘   └─────────┘   └─────────┘   └─────────┘    │
│       │              │              │              │         │
│ analysis_*.json  trends_*.json  risks_*.json  report_*.md  │
│                                                               │
│  Stage 8 (parallel to Stage 7)                                │
│  ┌─────────┐                                                 │
│  │VISUALIZE│ → charts/*.png (bar, pie, wordcloud, radar)     │
│  └─────────┘                                                 │
└──────────────────────────────────────────────────────────────┘
```

## Harness Engineering Layer

```
┌──────────────────────────────────────────────────────┐
│                  HARNSESS ENGINEERING                  │
│                                                       │
│  CLAUDE.md          Skills (9)        Hooks (2)      │
│  (Project           (Per-stage        (Auto-          │
│   Constitution)      capability        validation)     │
│                      encapsulation)                    │
│  · Anti-dump rule   · collect-news    · validate-     │
│  · File naming      · filter-ai         schema.py    │
│  · Tech stack       · extract-insights · check-stage- │
│  · Constraints      · cluster-hotspots  output.py    │
│                     · deep-analyze                    │
│                     · judge-trends                    │
│                     · assess-risks                    │
│                     · generate-report                 │
│                     · visualize                       │
└──────────────────────────────────────────────────────┘
```

## Data Flow by Batch Size

| Stage | Input per Claude Call | Claude Calls | Total Claude Usage |
|-------|-----------------------|--------------|--------------------|
| 0. Collect | N/A (Python only) | 0 | 0% |
| 1. Filter | 5 articles | 0-4 | Low |
| 2. Extract | 3 articles | 4-7 | Medium |
| 3. Cluster | Aggregated summaries | 1 | Low |
| 4. Analyze | 1 hotspot | 3-5 | High |
| 5. Trend | Aggregated stats | 1 | Low |
| 6. Risk | 3 articles | 2-5 | Medium |
| 7. Report | Aggregated all | 1 | Low |
| 8. Visualize | N/A (Python only) | 0 | 0% |

## Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Language | Python 3.10+ | Main implementation |
| Data Models | Pydantic v2 | Schema definition and validation |
| RSS Parsing | feedparser | News source fetching |
| Chinese NLP | jieba | Tokenization and keyword extraction |
| Vectorization | scikit-learn TfidfVectorizer | Document similarity |
| Clustering | DBSCAN (scikit-learn) | Hotspot detection |
| Visualization | matplotlib + plotly + wordcloud | Chart generation |
| Templates | Jinja2 | Report rendering |
| AI Analysis | Claude Code | Subjective tasks via Skills |
| Config | YAML | Pipeline configuration |
