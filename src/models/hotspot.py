"""Hotspot cluster model — groups of related AI news articles."""

from datetime import datetime
from typing import List

from pydantic import BaseModel, Field

from .news_item import Category


class HotspotCluster(BaseModel):
    """A cluster of related articles forming a news hotspot (Stage 3 output)."""

    id: str = Field(description="Unique cluster ID")
    title: str = Field(description="Short descriptive title of the hotspot")
    subtitle: str = Field(description="One-line summary of what happened")
    articles: List[str] = Field(description="NewsItem IDs belonging to this cluster")
    article_count: int = Field(description="Number of articles in cluster")
    total_impact_score: float = Field(description="Sum of individual article impact scores")
    primary_category: Category = Field(description="Dominant category of the cluster")
    secondary_categories: List[Category] = Field(
        default_factory=list, description="Secondary categories present"
    )
    keywords: List[str] = Field(description="Aggregated keywords from cluster articles")
    timeline_start: datetime = Field(description="Earliest article publish time")
    timeline_end: datetime = Field(description="Latest article publish time")
    geographic_focus: str = Field(
        default="Global", description="Geographic focus: China | Global | US | EU | etc."
    )
    source_diversity: int = Field(description="Number of unique sources in cluster")
    representative_urls: List[str] = Field(
        default_factory=list, description="1-3 URLs representing the cluster"
    )
