# Data Schema Documentation / 数据结构文档

## Design Philosophy

The schema is designed with the following principles:

1. **Structured, not summarized**: Every field has a defined enum/type, enabling programmatic filtering, aggregation, and comparison across days
2. **Multi-dimensional scoring**: Articles are scored on novelty, controversy, and actionability — enabling quantitative ranking beyond simple sentiment
3. **Entity extraction**: Companies, products, people, and organizations are extracted as first-class entities — building blocks for a knowledge graph over time
4. **Risk/Opportunity signals**: Forward-looking indicators are captured as structured signals, not buried in prose
5. **Stage-gated fields**: Fields are populated progressively through pipeline stages — Stage 0 adds identity, Stage 1 adds relevance, Stage 2 adds extraction, Stage 6 adds risk signals

## Core Data Models

### NewsItem (Stage 0-2-6)

The central data model. Each article is transformed from plain text into this structure.

```
NewsItem
├── Identity (Stage 0)
│   ├── id: str (UUID)
│   ├── source_url: str
│   ├── source_name: str
│   ├── language: "zh" | "en"
│   ├── publish_time: datetime
│   └── fetch_time: datetime
├── Content (Stage 0)
│   ├── title: str
│   ├── summary: str (first 300 chars)
│   └── full_text: str | None
├── AI Relevance (Stage 1)
│   ├── is_ai_related: bool
│   ├── ai_relevance_score: 0.0-1.0
│   └── relevance_reason: str
├── Structured Extraction (Stage 2)
│   ├── entities: Entity[]
│   │   ├── name: str
│   │   ├── type: "company" | "product" | "person" | "organization"
│   │   ├── role: "developer" | "investor" | "regulator" | "competitor" | "partner" | "mentioned"
│   │   └── significance: "key_player" | "mentioned" | "background"
│   ├── ai_technologies: str[]
│   ├── ai_domains: str[]
│   ├── keywords: str[]
│   ├── sentiment: "positive" | "negative" | "neutral" | "mixed" | None
│   ├── impact_level: "high" | "medium" | "low" | None
│   ├── categories: Category[]
│   ├── novelty_score: 0.0-1.0
│   ├── controversy_score: 0.0-1.0
│   └── actionability_score: 0.0-1.0
└── Risk & Opportunity (Stage 6)
    ├── risk_signals: RiskSignal[]
    └── opportunity_signals: OpportunitySignal[]
```

### Category Enum

```
"technology"    — New models, algorithms, hardware, infrastructure
"application"   — Product launches, enterprise use cases, industry penetration
"policy"        — Regulation, government action, international cooperation
"investment"    — Funding, M&A, IPO, corporate strategy
"research"      — Papers, benchmarks, datasets, academic findings
"ethics"        — Safety, bias, governance, societal impact
```

### Sentiment Enum

```
"positive"  — Breakthrough, progress, opportunity, funding, approval
"negative"  — Risk, threat, ban, failure, controversy
"neutral"   — Factual report without strong valence
"mixed"     — Contains both positive and negative elements
```

### RiskSignal

```
{
  "type": "regulatory" | "competitive" | "technical" | "market" | "ethical",
  "description": "1-2 sentence description",
  "severity": "critical" | "high" | "medium" | "low",
  "probability": "high" | "medium" | "low",
  "affected_entities": ["entity_name", ...]
}
```

### OpportunitySignal

```
{
  "type": "market_gap" | "tech_breakthrough" | "policy_tailwind" | "investment_signal",
  "description": "1-2 sentence description",
  "potential_scale": "large" | "medium" | "small",
  "time_horizon": "immediate" | "short_term" | "medium_term" | "long_term",
  "related_entities": ["entity_name", ...]
}
```

### HotspotCluster (Stage 3)

```
{
  "id": "hotspot-00",
  "title": "GPT-5 Launch Shakes Up AI Industry",
  "subtitle": "OpenAI's latest model triggers widespread industry response",
  "articles": ["article_id_1", "article_id_2", ...],
  "article_count": 5,
  "total_impact_score": 3.8,
  "primary_category": "technology",
  "secondary_categories": ["investment"],
  "keywords": ["GPT-5", "OpenAI", "LLM", "multimodal"],
  "timeline_start": "2026-05-11T08:00:00+08:00",
  "timeline_end": "2026-05-11T14:30:00+08:00",
  "geographic_focus": "Global",
  "source_diversity": 4,
  "representative_urls": ["url1", "url2", "url3"]
}
```

### DeepAnalysis (Stage 4)

```
{
  "hotspot_id": "hotspot-00",
  "background": "200-300 word context and what happened",
  "key_developments": ["chronological event 1", "event 2", ...],
  "stakeholder_analysis": "who benefits, who is threatened",
  "impact_analysis": "200-300 word assessment of implications",
  "related_historical_events": ["similar past event 1", ...],
  "expert_consensus": "what experts agree on",
  "expert_debate": "what is debated or uncertain",
  "outlook": "100-150 word forward-looking statement"
}
```

### TrendJudgment (Stage 5)

```
{
  "dimension": "technology" | "application" | "policy" | "investment",
  "direction": "accelerating" | "steady" | "decelerating" | "emerging",
  "confidence": 0.0-1.0,
  "evidence": ["hotspot_id_1", "article_id_1", ...],
  "counter_evidence": ["article_id_x", ...],
  "key_drivers": ["factor 1", "factor 2", ...],
  "key_barriers": ["factor 1", "factor 2", ...],
  "forecast_30d": "30-day forward-looking statement",
  "forecast_90d": "90-day forward-looking statement"
}
```

### DailyReport (Stage 7)

Top-level container for all daily output.

```
{
  "report_date": "2026-05-11",
  "generated_at": "2026-05-11T08:00:00+08:00",
  "executive_summary": "150-word bilingual overview",
  "hotspots": [HotspotCluster, ...],
  "deep_analyses": {"hotspot_id": DeepAnalysis, ...},
  "trends": {"dimension": TrendJudgment, ...},
  "risk_alerts": [RiskSignal, ...],
  "opportunity_alerts": [OpportunitySignal, ...],
  "total_articles_fetched": 117,
  "total_ai_related": 30,
  "total_hotspots": 3,
  "source_coverage": {"TechCrunch": 5, "机器之心": 4, ...},
  "pipeline_duration_seconds": 45.3,
  "stage_details": {"0-collect": {...}, ...}
}
```

## Why Not Just Summaries?

The schema is designed to enable:

1. **Cross-day comparisons**: Query "how has sentiment about LLMs changed over 30 days?"
2. **Entity tracking**: Track which companies appear most frequently, in what context
3. **Trend quantification**: Confidence scores enable programmatic trend detection
4. **Risk monitoring**: Structured signals can trigger alerts based on severity/probability thresholds
5. **Knowledge graph**: Entity relationships (developer/investor/competitor) build a network over time
