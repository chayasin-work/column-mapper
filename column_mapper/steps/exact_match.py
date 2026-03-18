"""Step 2: Exact match against the alias index."""

from __future__ import annotations

from column_mapper.models import ColumnMapping


def exact_match(normalized: str, alias_index: dict[str, str]) -> ColumnMapping | None:
    """O(1) dictionary lookup for an exact alias match.

    Args:
        normalized: Normalized column name (output of normalize()).
        alias_index: Flat dict mapping normalized aliases to canonical names,
            built by registry.build_alias_index().

    Returns:
        ColumnMapping with confidence=1.0 and match_method="exact" if found,
        None otherwise.
    """
    canonical = alias_index.get(normalized)
    if canonical is None:
        return None

    return ColumnMapping(
        original_name=normalized,
        canonical_name=canonical,
        confidence=1.0,
        match_method="exact",
        match_detail=f"exact match alias '{normalized}'",
        candidates=[{"name": canonical, "score": 1.0}],
    )
