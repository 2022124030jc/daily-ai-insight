"""Tests for Stage 0: News collection."""

import json

import pytest

import sys
sys.path.insert(0, "src")

from src.collector.sample_data import get_sample_articles
from src.collector.rss_fetcher import deduplicate


class TestSampleData:
    def test_has_20_articles(self):
        samples = get_sample_articles()
        assert len(samples) == 20

    def test_chinese_english_mix(self):
        samples = get_sample_articles()
        zh = [s for s in samples if s["language"] == "zh"]
        en = [s for s in samples if s["language"] == "en"]
        assert len(zh) == 10
        assert len(en) == 10

    def test_all_have_required_fields(self):
        samples = get_sample_articles()
        required = ["id", "source_url", "source_name", "language", "title", "summary"]
        for article in samples:
            for field in required:
                assert field in article, f"Missing {field} in {article['id']}"

    def test_all_ids_unique(self):
        samples = get_sample_articles()
        ids = [s["id"] for s in samples]
        assert len(ids) == len(set(ids))

    def test_all_titles_non_empty(self):
        samples = get_sample_articles()
        for article in samples:
            assert len(article["title"]) > 10

    def test_different_sources(self):
        samples = get_sample_articles()
        sources = set(s["source_name"] for s in samples)
        assert len(sources) >= 4


class TestDeduplication:
    def test_no_duplicates_in_unique(self):
        articles = [
            {"title": "Apple announces new AI features", "id": "1"},
            {"title": "Google releases new model", "id": "2"},
            {"title": "Meta open sources Llama 4", "id": "3"},
        ]
        result = deduplicate(articles)
        assert len(result) == 3

    def test_removes_near_duplicates(self):
        articles = [
            {"title": "OpenAI launches GPT-5 with multimodal capabilities", "id": "1"},
            {"title": "OpenAI launches GPT-5 with multimodal capabilities and new features", "id": "2"},
            {"title": "Meta releases Llama 4 open source model", "id": "3"},
        ]
        result = deduplicate(articles)
        assert len(result) == 2
        # GPT-5 articles should be merged, Llama 4 should stay
        titles = [r["title"] for r in result]
        assert any("Llama" in t for t in titles)

    def test_empty_list(self):
        result = deduplicate([])
        assert result == []

    def test_single_article(self):
        articles = [{"title": "Test article", "id": "1"}]
        result = deduplicate(articles)
        assert len(result) == 1
