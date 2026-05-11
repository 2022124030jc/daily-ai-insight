"""Tests for Stage 2: Structured extraction components."""

import pytest

import sys
sys.path.insert(0, "src")

from src.analysis.extractor import (
    pre_extract_article,
    pre_extract_domains,
    pre_extract_entities,
    pre_extract_technologies,
)
from src.analysis.nlp_utils import extract_keywords, tokenize_zh


class TestEntityExtraction:
    def test_extracts_openai(self):
        text = "OpenAI launched GPT-5 today, challenging Google and Anthropic."
        entities = pre_extract_entities(text, "en")
        names = [e["name"] for e in entities]
        assert "OpenAI" in names
        assert "Google" in names

    def test_extracts_chinese_company(self):
        text = "百度发布了文心一言新版本，字节跳动也在跟进大模型。"
        entities = pre_extract_entities(text, "zh")
        names = [e["name"] for e in entities]
        assert "百度" in names

    def test_all_entities_have_required_fields(self):
        text = "NVIDIA announced new GPU for AI training. Microsoft partners with OpenAI."
        entities = pre_extract_entities(text, "en")
        for entity in entities:
            assert "name" in entity
            assert "type" in entity
            assert "role" in entity
            assert "significance" in entity

    def test_no_duplicate_entities(self):
        text = "OpenAI OpenAI OpenAI launched GPT-5."
        entities = pre_extract_entities(text, "en")
        names = [e["name"] for e in entities]
        assert names.count("OpenAI") == 1


class TestTechnologyExtraction:
    def test_extracts_llm(self):
        text = "The new LLM uses Transformer architecture with RLHF training."
        techs = pre_extract_technologies(text)
        assert "LLM" in techs
        assert "Transformer" in techs

    def test_empty_for_non_ai_text(self):
        text = "The weather today is sunny with a chance of rain."
        techs = pre_extract_technologies(text)
        assert len(techs) == 0


class TestDomainExtraction:
    def test_extracts_healthcare_ai(self):
        text = "Healthcare AI is transforming drug discovery and medical imaging."
        domains = pre_extract_domains(text)
        assert "Healthcare AI" in domains

    def test_extracts_robotics(self):
        text = "Robotics companies are deploying humanoid robots in factories."
        domains = pre_extract_domains(text)
        assert "Robotics" in domains


class TestPreExtractArticle:
    def test_adds_all_pre_extraction_fields(self):
        article = {
            "id": "test-1",
            "title": "OpenAI releases GPT-5 with multimodal AI capabilities",
            "summary": "The new model uses Transformer architecture for Healthcare AI.",
            "language": "en",
        }
        result = pre_extract_article(article)
        assert "pre_extracted_entities" in result
        assert "pre_extracted_technologies" in result
        assert "pre_extracted_domains" in result
        assert "pre_extracted_keywords" in result


class TestChineseNLP:
    def test_tokenize_zh(self):
        text = "大模型技术正在快速发展"
        tokens = tokenize_zh(text)
        assert len(tokens) > 0
        assert "大模型" in tokens or "模型" in tokens

    def test_extract_keywords_zh(self):
        text = "人工智能大模型在医疗领域取得突破性进展"
        keywords = extract_keywords(text, "zh", top_k=5)
        assert len(keywords) > 0

    def test_extract_keywords_en(self):
        text = "Artificial intelligence models are making breakthroughs in healthcare"
        keywords = extract_keywords(text, "en", top_k=5)
        assert len(keywords) > 0
