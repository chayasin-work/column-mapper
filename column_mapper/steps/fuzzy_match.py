"""Step 3: Fuzzy match using rapidfuzz."""

from __future__ import annotations

from rapidfuzz import process, fuzz

from column_mapper.models import ColumnMapping


def fuzzy_match(
    normalized: str,
    alias_index: dict[str, str],
    threshold: int = 85,
    top_k: int = 3,
) -> ColumnMapping | None:
    """Find the best fuzzy match against all known aliases.

    Uses rapidfuzz's WRatio scorer which handles partial matches
    and token reordering well — effective for Thai typos within
    the same language.

    Args:
        normalized: Normalized column name.
        alias_index: Flat dict {normalized_alias: canonical_name}.
        threshold: Minimum score (0-100) to accept a match.
        top_k: Number of candidate alternatives to return.

    Returns:
        ColumnMapping with confidence = score/100 if best score >= threshold,
        None if no match meets the threshold.
    """
    if not normalized or not alias_index:
        return None

    # Extract top-k matches from alias keys
    results = process.extract(
        normalized,
        alias_index.keys(),
        scorer=fuzz.WRatio,
        limit=top_k,
    )

    if not results:
        return None

    # Build candidates list
    candidates = []
    for alias, score, _idx in results:
        candidates.append({
            "name": alias_index[alias],
            "alias": alias,
            "score": round(score / 100, 4),
        })

    best_alias, best_score, _ = results[0]
    if best_score < threshold:
        return None

    canonical = alias_index[best_alias]
    return ColumnMapping(
        original_name=normalized,
        canonical_name=canonical,
        confidence=round(best_score / 100, 4),
        match_method="fuzzy",
        match_detail=f"fuzzy match alias '{best_alias}' score={best_score:.0f}",
        candidates=candidates,
    )
