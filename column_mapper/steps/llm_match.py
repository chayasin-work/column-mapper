"""Step 5: LLM match via a pluggable LLM provider.

Delegates column classification to whichever LLM provider
(Ollama / Gemini / Claude) is configured in MappingConfig.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from column_mapper.llm.base import BaseLLMProvider

from column_mapper.models import ColumnMapping

logger = logging.getLogger(__name__)


def llm_match(
    col_name: str,
    sample_values: list[str],
    registry: dict,
    provider: "BaseLLMProvider | None" = None,
) -> ColumnMapping | None:
    """Attempt to classify a column using an LLM provider.

    Args:
        col_name: Original column name.
        sample_values: Sample values from the column.
        registry: Parsed registry dict.
        provider: An LLM provider instance (from get_llm_provider).

    Returns:
        ColumnMapping if the LLM returns a valid classification, None otherwise.
    """
    if provider is None:
        logger.debug("No LLM provider configured — skipping LLM match")
        return None

    result = provider.classify_column(col_name, sample_values, registry)
    if result is None:
        return None

    canonical = result.get("canonical_name")
    if canonical is None:
        return None

    # Validate that canonical name exists in registry
    if canonical not in registry:
        logger.warning(
            "LLM returned unknown canonical name '%s' — discarding", canonical
        )
        return None

    return ColumnMapping(
        original_name=col_name,
        canonical_name=canonical,
        confidence=min(float(result.get("confidence", 0.7)), 1.0),
        match_method="llm",
        match_detail=f"llm ({type(provider).__name__}): {result.get('detail', '')}",
    )
