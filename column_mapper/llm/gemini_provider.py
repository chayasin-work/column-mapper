"""Gemini LLM provider — Google Gemini API."""

from __future__ import annotations

import logging

from column_mapper.llm.base import BaseLLMProvider, build_prompt, parse_llm_response

logger = logging.getLogger(__name__)


class GeminiProvider(BaseLLMProvider):
    """Classify columns using Google Gemini API.

    Requires:
        - ``google-genai`` package: ``pip install google-genai``
        - GEMINI_API_KEY environment variable or constructor arg.

    Args:
        api_key: Gemini API key.
        model: Model name (default: gemini-2.0-flash).
    """

    DEFAULT_MODEL = "gemini-2.0-flash"

    def __init__(self, api_key: str, model: str = ""):
        if not api_key:
            raise ValueError(
                "Gemini API key is required. Set GEMINI_API_KEY in .env "
                "or pass gemini_api_key to MappingConfig."
            )
        self.api_key = api_key
        self.model = model or self.DEFAULT_MODEL

    def classify_column(
        self,
        col_name: str,
        sample_values: list[str],
        registry: dict,
    ) -> dict | None:
        try:
            from google import genai
        except ImportError:
            logger.error(
                "google-genai not installed. Install with: pip install google-genai"
            )
            return None

        prompt = build_prompt(col_name, sample_values, registry)

        try:
            client = genai.Client(api_key=self.api_key)
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
            )
            raw_text = response.text or ""
            return parse_llm_response(raw_text)
        except Exception as exc:
            logger.warning("Gemini classify_column failed: %s", exc)
            return None
