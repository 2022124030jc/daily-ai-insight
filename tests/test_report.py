"""Tests for Stage 7: Report compilation."""

import pytest

import sys
sys.path.insert(0, "src")

from src.report.template import build_report_data, render_report


class TestReportRendering:
    def test_builds_valid_report_data(self):
        clusters = [{
            "id": "hotspot-00",
            "title": "GPT-5 Launch",
            "article_count": 3,
            "source_diversity": 2,
            "total_impact_score": 2.5,
            "primary_category": "technology",
            "geographic_focus": "Global",
            "keywords": ["GPT-5", "OpenAI", "LLM"],
            "representative_urls": ["http://example.com/1"],
        }]
        analyses = [{
            "hotspot_id": "hotspot-00",
            "background": "Test background.",
            "key_developments": ["Event 1", "Event 2"],
            "stakeholder_analysis": "Test stakeholders.",
            "impact_analysis": "Test impact.",
            "related_historical_events": [],
            "expert_consensus": "Test consensus.",
            "expert_debate": "Test debate.",
            "outlook": "Test outlook.",
        }]
        trends = [
            {
                "dimension": "technology", "direction": "accelerating",
                "confidence": 0.85, "evidence": [], "counter_evidence": [],
                "key_drivers": ["Model releases"], "key_barriers": ["Cost"],
                "forecast_30d": "Continued progress.", "forecast_90d": "Major advances.",
            }
        ]
        risk_assessments = [
            {
                "article_id": "a1",
                "risk_signals": [],
                "opportunity_signals": [],
            }
        ]
        articles = [{"id": "a1", "source_name": "TechCrunch"}]
        chart_paths = [{"title": "Test Chart", "path": "charts/test.png"}]

        data = build_report_data(
            "2026-05-11", clusters, analyses, trends, risk_assessments,
            articles, {"total_duration": 5.0}, chart_paths,
        )

        assert data["report_date"] == "2026-05-11"
        assert len(data["hotspots"]) == 1
        assert "hotspot-00" in data["deep_analyses"]
        assert "technology" in data["trends"]
        assert data["total_hotspots"] == 1

    def test_renders_markdown(self):
        data = {
            "report_date": "2026-05-11",
            "generated_at": "2026-05-11T10:00:00",
            "executive_summary": "Test summary.",
            "hotspots": [],
            "deep_analyses": {},
            "trends": {},
            "risk_alerts": [],
            "opportunity_alerts": [],
            "total_articles_fetched": 10,
            "total_ai_related": 8,
            "total_hotspots": 0,
            "source_count": 3,
            "source_coverage": {"TechCrunch": 5},
            "pipeline_duration_seconds": 5.0,
            "chart_paths": [],
        }
        markdown = render_report(data)
        assert "AI 舆情分析日报" in markdown
        assert "2026-05-11" in markdown
        assert "Test summary" in markdown
        assert "热点" in markdown or "Hotspots" in markdown


class TestModelValidation:
    def test_news_item_validation(self):
        from src.models.news_item import NewsItem
        from datetime import datetime, timezone

        item = NewsItem(
            id="test-001",
            source_url="https://example.com",
            source_name="Test Source",
            language="zh",
            publish_time=datetime.now(tz=timezone.utc),
            fetch_time=datetime.now(tz=timezone.utc),
            title="Test article about AI",
            summary="A test summary about artificial intelligence.",
            is_ai_related=True,
            ai_relevance_score=0.9,
            relevance_reason="Test reason",
        )
        assert item.is_ai_related is True
        assert item.ai_relevance_score == 0.9

    def test_news_item_json_roundtrip(self):
        from src.models.news_item import NewsItem
        from datetime import datetime, timezone

        now = datetime.now(tz=timezone.utc)
        item = NewsItem(
            id="test-001",
            source_url="https://example.com",
            source_name="Test Source",
            language="en",
            publish_time=now,
            fetch_time=now,
            title="AI breakthrough",
            summary="Important AI news.",
        )
        json_str = item.model_dump_json()
        restored = NewsItem.model_validate_json(json_str)
        assert restored.id == item.id
        assert restored.title == item.title

    def test_trend_judgment_validation(self):
        from src.models.trend import TrendJudgment, TrendDimension, TrendDirection

        trend = TrendJudgment(
            dimension=TrendDimension.TECHNOLOGY,
            direction=TrendDirection.ACCELERATING,
            confidence=0.8,
            evidence=["article-1"],
            key_drivers=["Innovation"],
            key_barriers=["Cost"],
            forecast_30d="More progress.",
            forecast_90d="Major shift.",
        )
        assert trend.dimension == "technology"
        assert 0.0 <= trend.confidence <= 1.0

    def test_hotspot_cluster_validation(self):
        from src.models.hotspot import HotspotCluster
        from src.models.news_item import Category
        from datetime import datetime, timezone

        now = datetime.now(tz=timezone.utc)
        hotspot = HotspotCluster(
            id="hotspot-01",
            title="Test Hotspot",
            subtitle="A test cluster",
            articles=["a1", "a2"],
            article_count=2,
            total_impact_score=1.5,
            primary_category=Category.TECHNOLOGY,
            keywords=["AI", "GPT"],
            timeline_start=now,
            timeline_end=now,
            source_diversity=2,
        )
        assert hotspot.article_count == 2
        assert hotspot.primary_category == "technology"
