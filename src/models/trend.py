"""Trend judgment models for cross-article insight extraction."""

from enum import Enum
from typing import List

from pydantic import BaseModel, Field


class TrendDimension(str, Enum):
    TECHNOLOGY = "technology"
    APPLICATION = "application"
    POLICY = "policy"
    INVESTMENT = "investment"


class TrendDirection(str, Enum):
    ACCELERATING = "accelerating"
    STEADY = "steady"
    DECELERATING = "decelerating"
    EMERGING = "emerging"


class TrendJudgment(BaseModel):
    """A trend assessment for one dimension based on daily news (Stage 5 output)."""

    dimension: TrendDimension = Field(description="Trend dimension assessed")
    direction: TrendDirection = Field(description="Current direction of the trend")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in this assessment (0-1)")
    evidence: List[str] = Field(description="Article IDs supporting this trend")
    counter_evidence: List[str] = Field(
        default_factory=list, description="Article IDs contradicting this trend"
    )
    key_drivers: List[str] = Field(description="Key factors driving this trend")
    key_barriers: List[str] = Field(description="Key factors blocking this trend")
    forecast_30d: str = Field(description="30-day forward-looking forecast")
    forecast_90d: str = Field(description="90-day forward-looking forecast")
