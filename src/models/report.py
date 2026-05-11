"""Daily report model — the final compiled AI insight daily report."""

from datetime import datetime
from typing import Dict, List

from pydantic import BaseModel, Field

from .hotspot import HotspotCluster
from .news_item import OpportunitySignal, RiskSignal
from .trend import TrendDimension, TrendJudgment


class DeepAnalysis(BaseModel):
    """In-depth analysis of a hotspot cluster (Stage 4 output)."""

    hotspot_id: str = Field(description="Corresponding HotspotCluster ID")
    background: str = Field(description="200-300 word background of the event")
    key_developments: List[str] = Field(description="Chronological key events")
    stakeholder_analysis: str = Field(description="Who wins, who loses")
    impact_analysis: str = Field(description="200-300 word impact assessment")
    related_historical_events: List[str] = Field(
        default_factory=list, description="Similar past events for context"
    )
    expert_consensus: str = Field(description="What experts generally agree on")
    expert_debate: str = Field(description="What experts disagree on or is uncertain")
    outlook: str = Field(description="100-150 word forward-looking statement")


class DailyReport(BaseModel):
    """Complete AI daily report (Stage 7 output)."""

    report_date: str = Field(description="Report date in YYYY-MM-DD format")
    generated_at: datetime = Field(description="Report generation timestamp")
    executive_summary: str = Field(description="150-word bilingual overview")

    # Hotspots
    hotspots: List[HotspotCluster] = Field(description="Top 3-5 hotspots of the day")
    deep_analyses: Dict[str, DeepAnalysis] = Field(
        default_factory=dict, description="hotspot_id -> DeepAnalysis"
    )

    # Trends
    trends: Dict[str, TrendJudgment] = Field(
        default_factory=dict, description="dimension -> TrendJudgment"
    )

    # Alerts
    risk_alerts: List[RiskSignal] = Field(description="Risk signals identified")
    opportunity_alerts: List[OpportunitySignal] = Field(description="Opportunity signals identified")

    # Statistics
    total_articles_fetched: int = Field(default=0)
    total_ai_related: int = Field(default=0)
    total_hotspots: int = Field(default=0)
    source_coverage: Dict[str, int] = Field(
        default_factory=dict, description="source_name -> article count"
    )

    # Metadata
    pipeline_duration_seconds: float = Field(default=0.0)
    stage_details: Dict[str, dict] = Field(
        default_factory=dict, description="Per-stage timing and stats"
    )
