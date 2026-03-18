"""Tests for LLM provider abstraction."""

import json
import pytest

from column_mapper.llm.base import build_prompt, parse_llm_response
from column_mapper.llm.factory import get_llm_provider


class TestBuildPrompt:
    """Test prompt generation."""

    def test_prompt_includes_column_name(self):
        registry = {
            "CID": {
                "description": "Citizen ID",
                "aliases": ["เลขบัตรประชาชน", "citizen_id"],
            },
        }
        prompt = build_prompt("id_number", ["123"], registry)
        assert "id_number" in prompt
        assert "CID" in prompt
        assert "Citizen ID" in prompt

    def test_prompt_includes_samples(self):
        registry = {"CID": {"description": "Test", "aliases": ["cid"]}}
        prompt = build_prompt("col", ["val1", "val2"], registry)
        assert "val1" in prompt
        assert "val2" in prompt

    def test_prompt_no_samples(self):
        registry = {"CID": {"description": "Test", "aliases": ["cid"]}}
        prompt = build_prompt("col", [], registry)
        assert "Sample values" not in prompt


class TestParseLLMResponse:
    """Test LLM response parsing."""

    def test_valid_json(self):
        raw = json.dumps({
            "canonical_name": "CID",
            "confidence": 0.9,
            "reason": "matches citizen ID pattern",
        })
        result = parse_llm_response(raw)
        assert result is not None
        assert result["canonical_name"] == "CID"
        assert result["confidence"] == 0.9
        assert "citizen ID" in result["detail"]

    def test_json_with_markdown_fences(self):
        raw = '```json\n{"canonical_name": "CID", "confidence": 0.85, "reason": "test"}\n```'
        result = parse_llm_response(raw)
        assert result is not None
        assert result["canonical_name"] == "CID"

    def test_null_canonical(self):
        raw = json.dumps({
            "canonical_name": None,
            "confidence": 0.0,
            "reason": "no match",
        })
        result = parse_llm_response(raw)
        assert result is not None
        assert result["canonical_name"] is None

    def test_invalid_json(self):
        result = parse_llm_response("not json at all")
        assert result is None

    def test_missing_canonical_name_key(self):
        raw = json.dumps({"wrong_key": "CID"})
        result = parse_llm_response(raw)
        assert result is None


class TestGetLLMProvider:
    """Test the provider factory."""

    def test_ollama_provider(self):
        provider = get_llm_provider("ollama")
        assert type(provider).__name__ == "OllamaProvider"

    def test_gemini_provider(self):
        provider = get_llm_provider("gemini", gemini_api_key="test-key")
        assert type(provider).__name__ == "GeminiProvider"

    def test_claude_provider(self):
        provider = get_llm_provider("claude", claude_api_key="test-key")
        assert type(provider).__name__ == "ClaudeProvider"

    def test_unknown_provider_raises(self):
        with pytest.raises(ValueError, match="Unknown LLM provider"):
            get_llm_provider("openai")

    def test_ollama_custom_host(self):
        provider = get_llm_provider("ollama", ollama_host="http://myhost:11434")
        assert provider.host == "http://myhost:11434"

    def test_ollama_custom_model(self):
        provider = get_llm_provider("ollama", model="mistral")
        assert provider.model == "mistral"

    def test_gemini_missing_key_raises(self):
        with pytest.raises(ValueError, match="API key is required"):
            get_llm_provider("gemini", gemini_api_key="")

    def test_claude_missing_key_raises(self):
        with pytest.raises(ValueError, match="API key is required"):
            get_llm_provider("claude", claude_api_key="")
