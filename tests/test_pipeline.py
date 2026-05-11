"""Integration tests for pipeline stages (using sample data)."""

import json
from pathlib import Path

import pytest

import sys
sys.path.insert(0, "src")

from src.pipeline.stage_0_collect import collect
from src.pipeline.stage_1_filter import filter_news
from src.pipeline.stage_2_extract import extract_news
from src.pipeline.stage_3_cluster import cluster_news
from src.pipeline.stage_4_analyze import analyze_hotspots
from src.pipeline.stage_5_trend import judge_trends
from src.pipeline.stage_6_risk import assess_risks
from src.pipeline.stage_7_report import compile_report
from src.pipeline.stage_8_visualize import visualize


TEST_DATE = "2026-05-11"


class TestPipelineIntegration:
    """Test the full pipeline end-to-end with sample data fallback."""

    def test_stage_0_collect_min_articles(self):
        result = collect(TEST_DATE)
        assert result["total_count"] >= 10

    def test_stage_1_filter_ai_related(self):
        filter_news(TEST_DATE)
        path = Path(f"data/filtered/filtered_news_{TEST_DATE}.json")
        assert path.exists()
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data["total_count"] > 0
        assert data["ai_related_count"] > 0

    def test_stage_2_extract_has_keywords(self):
        extract_news(TEST_DATE)
        path = Path(f"data/extracted/extracted_news_{TEST_DATE}.json")
        assert path.exists()
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data["total_count"] > 0
        # At least one article should have keywords
        articles = data["articles"]
        if articles:
            assert any(len(a.get("keywords", [])) > 0 for a in articles)

    def test_stage_3_cluster_produces_output(self):
        cluster_news(TEST_DATE)
        path = Path(f"data/clustered/clusters_{TEST_DATE}.json")
        assert path.exists()
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Clustering may produce 0 clusters if data is too diverse, but file must exist
        assert "clusters" in data

    def test_stage_4_analyze_output_format(self):
        analyze_hotspots(TEST_DATE)
        path = Path(f"data/analyzed/analysis_{TEST_DATE}.json")
        assert path.exists()

    def test_stage_5_trends_four_dimensions(self):
        judge_trends(TEST_DATE)
        path = Path(f"data/trends/trends_{TEST_DATE}.json")
        assert path.exists()
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data["total_dimensions"] == 4

    def test_stage_6_risk_output_format(self):
        assess_risks(TEST_DATE)
        path = Path(f"data/risks/risks_{TEST_DATE}.json")
        assert path.exists()
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert "assessments" in data
        assert "total_risk_signals" in data
        assert "total_opportunity_signals" in data

    def test_stage_7_report_generated(self):
        result = compile_report(TEST_DATE, {"total_duration": 0})
        path = Path("output/reports") / f"daily_report_{TEST_DATE}.md"
        assert path.exists()
        content = path.read_text(encoding="utf-8")
        assert len(content) > 1000
        assert "热点" in content or "Hotspots" in content

    def test_stage_8_charts_generated(self):
        result = visualize(TEST_DATE)
        assert result["chart_count"] >= 3
        chart_dir = Path("output/charts")
        png_files = list(chart_dir.glob("*.png"))
        assert len(png_files) >= 3

    def test_full_pipeline_outputs_exist(self):
        """Verify all stage outputs exist after a complete run."""
        expected_outputs = [
            f"data/raw/raw_news_{TEST_DATE}.json",
            f"data/filtered/filtered_news_{TEST_DATE}.json",
            f"data/extracted/extracted_news_{TEST_DATE}.json",
            f"data/clustered/clusters_{TEST_DATE}.json",
            f"data/analyzed/analysis_{TEST_DATE}.json",
            f"data/trends/trends_{TEST_DATE}.json",
            f"data/risks/risks_{TEST_DATE}.json",
            f"output/reports/daily_report_{TEST_DATE}.md",
        ]
        for path_str in expected_outputs:
            path = Path(path_str)
            assert path.exists(), f"Missing output: {path_str}"
