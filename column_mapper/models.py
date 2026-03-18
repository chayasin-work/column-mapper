"""Data models for column mapping results."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ColumnMapping:
    """Result of mapping a single column through the matching pipeline.

    Attributes:
        original_name: Raw input column name.
        canonical_name: Matched standard name, or None if unknown.
        confidence: Match confidence score from 0.0 to 1.0.
        match_method: Which step produced the match
            ("exact", "fuzzy", "embedding", "llm", "unknown").
        match_detail: Human-readable explanation of the match.
        is_compound: True if the column likely contains multiple fields
            (e.g. full name = first + last).
        compound_hint: Suggested sub-fields if compound
            (e.g. ["FIRSTNAME", "LASTNAME"]).
        candidates: Top-k alternative matches with scores, for audit.
    """

    original_name: str
    canonical_name: str | None = None
    confidence: float = 0.0
    match_method: str = "unknown"
    match_detail: str = ""
    is_compound: bool = False
    compound_hint: list[str] = field(default_factory=list)
    candidates: list[dict] = field(default_factory=list)

    def __repr__(self) -> str:
        canon = self.canonical_name or "UNKNOWN"
        return (
            f"ColumnMapping('{self.original_name}' → {canon}, "
            f"confidence={self.confidence:.2f}, method={self.match_method})"
        )
