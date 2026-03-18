"""Base class and shared prompt builder for LLM column classification."""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class BaseLLMProvider(ABC):
    """Abstract base class for LLM-based column classification."""

    @abstractmethod
    def classify_column(
        self,
        col_name: str,
        sample_values: list[str],
        registry: dict,
    ) -> dict | None:
        """Classify a column name against the canonical registry.

        Args:
            col_name: Original column name.
            sample_values: Sample values from the column.
            registry: Parsed registry dict.

        Returns:
            Dict with keys: canonical_name (str), confidence (float),
            detail (str).  Or None if classification fails.
        """


def build_prompt(
    col_name: str,
    sample_values: list[str],
    registry: dict,
) -> str:
    """Build a structured prompt for LLM column classification.

    Args:
        col_name: Original column name.
        sample_values: Sample values from the column.
        registry: Parsed registry dict.

    Returns:
        Prompt string ready to send to any LLM.
    """
    # Build canonical list
    canonical_list = []
    for canonical, entry in registry.items():
        desc = entry.get("description", "")
        aliases = entry.get("aliases", [])
        alias_str = ", ".join(str(a) for a in aliases[:5])
        canonical_list.append(f"  - {canonical}: {desc} (aliases: {alias_str})")

    canonicals_block = "\n".join(canonical_list)

    samples_str = ", ".join(str(v) for v in sample_values[:5])
    samples_block = f"\nSample values: {samples_str}" if samples_str else ""

    return f"""You are a data column classifier. Given a column name and optional sample values, determine which canonical column it maps to.

Canonical columns:
{canonicals_block}

Column name: "{col_name}"{samples_block}

Respond with ONLY a JSON object (no markdown, no explanation):
{{"canonical_name": "<CANONICAL_NAME or null>", "confidence": <0.0-1.0>, "reason": "<brief explanation>"}}

If the column does not match any canonical column, set canonical_name to null and confidence to 0.0."""


def parse_llm_response(raw: str) -> dict | None:
    """Extract JSON from an LLM response string.

    Handles common issues: markdown fences, extra whitespace, etc.

    Returns:
        Parsed dict or None on failure.
    """
    text = raw.strip()

    # Strip markdown code fences
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first and last ``` lines
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines).strip()

    try:
        data = json.loads(text)
        if isinstance(data, dict) and "canonical_name" in data:
            return {
                "canonical_name": data.get("canonical_name"),
                "confidence": float(data.get("confidence", 0.0)),
                "detail": str(data.get("reason", "")),
            }
    except (json.JSONDecodeError, ValueError) as exc:
        logger.warning("Failed to parse LLM response: %s", exc)

    return None
