"""Core data models for AI news articles with structured extraction."""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class Sentiment(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    MIXED = "mixed"


class ImpactLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Category(str, Enum):
    TECHNOLOGY = "technology"
    APPLICATION = "application"
    POLICY = "policy"
    INVESTMENT = "investment"
    RESEARCH = "research"
    ETHICS = "ethics"


class Entity(BaseModel):
    """Companies, products, people, or organizations mentioned in an article."""

    name: str = Field(description="Entity name")
    type: str = Field(description="Entity type: company | product | person | organization")
    role: str = Field(
        description="Entity role: developer | investor | regulator | competitor | partner | mentioned"
    )
    significance: str = Field(
        description="How central the entity is: key_player | mentioned | background"
    )


class RiskSignal(BaseModel):
    """A risk identified from AI news."""

    type: str = Field(
        description="Risk category: regulatory | competitive | technical | market | ethical"
    )
    description: str = Field(description="Risk description in 1-2 sentences")
    severity: str = Field(description="Severity level: critical | high | medium | low")
    probability: str = Field(description="Likelihood: high | medium | low")
    affected_entities: List[str] = Field(
        default_factory=list, description="Entities affected by this risk"
    )


class OpportunitySignal(BaseModel):
    """An opportunity identified from AI news."""

    type: str = Field(
        description="Opportunity category: market_gap | tech_breakthrough | policy_tailwind | investment_signal"
    )
    description: str = Field(description="Opportunity description in 1-2 sentences")
    potential_scale: str = Field(description="Scale: large | medium | small")
    time_horizon: str = Field(
        description="When actionable: immediate | short_term | medium_term | long_term"
    )
    related_entities: List[str] = Field(
        default_factory=list, description="Entities related to this opportunity"
    )


class NewsItem(BaseModel):
    """Structured representation of an AI news article after extraction (Stage 2 output)."""

    # Identity (Stage 0)
    id: str = Field(description="Unique article ID (UUID)")
    source_url: str = Field(description="Original article URL")
    source_name: str = Field(description="Source name, e.g. 机器之心, TechCrunch")
    language: str = Field(description="Article language: zh | en")
    publish_time: datetime = Field(description="Article publish timestamp")
    fetch_time: datetime = Field(description="When we fetched this article")

    # Content (Stage 0)
    title: str = Field(description="Article title")
    summary: str = Field(description="Article summary or first 200 chars")
    full_text: Optional[str] = Field(default=None, description="Full article body if available")

    # AI Relevance (Stage 1)
    is_ai_related: bool = Field(default=False, description="Whether article is AI-related")
    ai_relevance_score: float = Field(
        default=0.0, ge=0.0, le=1.0, description="AI relevance score 0.0-1.0"
    )
    relevance_reason: str = Field(
        default="", description="Brief explanation of relevance classification"
    )

    # Structured Extraction (Stage 2)
    entities: List[Entity] = Field(default_factory=list)
    ai_technologies: List[str] = Field(
        default_factory=list,
        description="AI technologies mentioned: LLM, CV, RL, etc.",
    )
    ai_domains: List[str] = Field(
        default_factory=list,
        description="AI application domains: Healthcare AI, Autonomous Driving, etc.",
    )
    keywords: List[str] = Field(default_factory=list, description="Extracted keywords")
    sentiment: Optional[Sentiment] = Field(default=None, description="Overall sentiment")
    impact_level: Optional[ImpactLevel] = Field(default=None, description="Industry impact level")
    categories: List[Category] = Field(
        default_factory=list, description="Article categories"
    )

    # Multi-dimensional scoring (Stage 2)
    novelty_score: float = Field(
        default=0.0, ge=0.0, le=1.0, description="How novel/surprising (0-1)"
    )
    controversy_score: float = Field(
        default=0.0, ge=0.0, le=1.0, description="How debated/controversial (0-1)"
    )
    actionability_score: float = Field(
        default=0.0, ge=0.0, le=1.0, description="How actionable for decision-making (0-1)"
    )

    # Risk & Opportunity (Stage 6)
    risk_signals: List[RiskSignal] = Field(default_factory=list)
    opportunity_signals: List[OpportunitySignal] = Field(default_factory=list)
