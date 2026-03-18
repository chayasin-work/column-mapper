"""Claude LLM provider — Anthropic Claude API."""

from __future__ import annotations

import logging

from column_mapper.llm.base import BaseLLMProvider, build_prompt, parse_llm_response

logger = logging.getLogger(__name__)


class ClaudeProvider(BaseLLMProvider):
    """Classify columns using the Anthropic Claude API.

    Requires:
        - ``anthropic`` package: ``pip install anthropic``
        - ANTHROPIC_API_KEY environment variable or constructor arg.

    Args:
        api_key: Anthropic API key.
        model: Model name (default: claude-sonnet-4-20250514).
    """

    DEFAULT_MODEL = "claude-sonnet-4-20250514"

    def __init__(self, api_key: str, model: str = ""):
        if not api_key:
            raise ValueError(
                "Anthropic API key is required. Set ANTHROPIC_API_KEY in .env "
                "or pass claude_api_key to MappingConfig."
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
            import anthropic
        except ImportError:
            logger.error(
                "anthropic not installed. Install with: pip install anthropic"
            )
            return None

        prompt = build_prompt(col_name, sample_values, registry)

        try:
            client = anthropic.Anthropic(api_key=self.api_key)
            message = client.messages.create(
                model=self.model,
                max_tokens=256,
                messages=[{"role": "user", "content": prompt}],
            )
            raw_text = message.content[0].text if message.content else ""
            return parse_llm_response(raw_text)
        except Exception as exc:
            logger.warning("Claude classify_column failed: %s", exc)
            return None
