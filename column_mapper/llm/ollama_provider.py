"""Ollama LLM provider — local model via REST API."""

from __future__ import annotations

import json
import logging

from column_mapper.llm.base import BaseLLMProvider, build_prompt, parse_llm_response

logger = logging.getLogger(__name__)


class OllamaProvider(BaseLLMProvider):
    """Classify columns using a local Ollama instance.

    Requires:
        - Ollama running locally (or at a custom host)
        - ``httpx`` package: ``pip install httpx``

    Args:
        model: Ollama model name (default: llama3.2).
        host: Ollama API base URL.
    """

    DEFAULT_MODEL = "llama3.2"

    def __init__(self, model: str = "", host: str = "http://localhost:11434"):
        self.model = model or self.DEFAULT_MODEL
        self.host = host.rstrip("/")

    def classify_column(
        self,
        col_name: str,
        sample_values: list[str],
        registry: dict,
    ) -> dict | None:
        try:
            import httpx
        except ImportError:
            logger.error(
                "httpx not installed. Install with: pip install httpx"
            )
            return None

        prompt = build_prompt(col_name, sample_values, registry)

        try:
            resp = httpx.post(
                f"{self.host}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.1},
                },
                timeout=60.0,
            )
            resp.raise_for_status()
            body = resp.json()
            raw_text = body.get("response", "")
            return parse_llm_response(raw_text)
        except Exception as exc:
            logger.warning("Ollama classify_column failed: %s", exc)
            return None
