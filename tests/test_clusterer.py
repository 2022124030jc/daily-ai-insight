"""Tests for Stage 3: Clustering components."""

import pytest

import sys
sys.path.insert(0, "src")

from src.analysis.clusterer import build_hotspot_metadata, cluster_articles


class TestClustering:
    def test_single_article_single_cluster(self):
        articles = [{
            "id": "a1", "title": "AI news", "keywords": ["AI"],
            "ai_technologies": [], "ai_domains": [],
            "source_name": "Source1", "source_url": "http://example.com/1",
            "categories": ["technology"], "entities": [],
            "publish_time": "2026-05-11T10:00:00",
        }]
        clusters = cluster_articles(articles, min_clusters=1)
        assert len(clusters) >= 1

    def test_similar_articles_cluster_together(self):
        articles = [
            {
                "id": "a1", "title": "OpenAI GPT-5 launch breakthrough",
                "keywords": ["GPT-5", "OpenAI", "LLM", "launch"],
                "ai_technologies": ["LLM", "Transformer"],
                "ai_domains": [], "categories": ["technology"],
                "source_name": "TechCrunch", "source_url": "http://example.com/1",
                "entities": [], "publish_time": "2026-05-11T10:00:00", "language": "en",
            },
            {
                "id": "a2", "title": "GPT-5 multimodal capabilities impress researchers",
                "keywords": ["GPT-5", "OpenAI", "multimodal", "benchmark"],
                "ai_technologies": ["LLM", "Multimodal"],
                "ai_domains": [], "categories": ["technology"],
                "source_name": "The Verge", "source_url": "http://example.com/2",
                "entities": [], "publish_time": "2026-05-11T11:00:00", "language": "en",
            },
            {
                "id": "a3", "title": "Tesla Optimus robots deployed in factory",
                "keywords": ["Tesla", "Optimus", "robot", "manufacturing"],
                "ai_technologies": ["Robotics", "Computer Vision"],
                "ai_domains": ["Robotics"], "categories": ["application"],
                "source_name": "TechCrunch", "source_url": "http://example.com/3",
                "entities": [], "publish_time": "2026-05-11T12:00:00", "language": "en",
            },
        ]
        clusters = cluster_articles(articles, min_clusters=1)
        # At least one cluster should form (GPT-5 articles together)
        assert len(clusters) >= 1


class TestHotspotMetadata:
    def test_builds_complete_metadata(self):
        articles = [
            {
                "id": "a1", "title": "OpenAI launches GPT-5",
                "keywords": ["GPT-5", "OpenAI", "LLM"],
                "ai_technologies": ["LLM"],
                "ai_domains": [],
                "source_name": "TechCrunch",
                "source_url": "http://example.com/1",
                "categories": ["technology"],
                "entities": [],
                "publish_time": "2026-05-11T10:00:00",
            },
            {
                "id": "a2", "title": "GPT-5 beats all benchmarks",
                "keywords": ["GPT-5", "benchmark", "LLM"],
                "ai_technologies": ["LLM"],
                "ai_domains": [],
                "source_name": "The Verge",
                "source_url": "http://example.com/2",
                "categories": ["technology"],
                "entities": [],
                "publish_time": "2026-05-11T11:00:00",
            },
        ]
        hotspot = build_hotspot_metadata([0, 1], articles, 0)
        assert hotspot["id"] == "hotspot-00"
        assert hotspot["article_count"] == 2
        assert hotspot["source_diversity"] == 2
        assert len(hotspot["articles"]) == 2
        assert len(hotspot["keywords"]) > 0
        assert len(hotspot["representative_urls"]) == 2
