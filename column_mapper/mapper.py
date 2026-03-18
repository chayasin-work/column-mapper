"""Main orchestrator — map_column, map_dataframe, compound detection, feedback."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from statistics import mean

import pandas as pd

from column_mapper.config import MappingConfig, DEFAULT_CONFIG
from column_mapper.models import ColumnMapping
from column_mapper.registry import load_registry, build_alias_index
from column_mapper.steps.normalize import normalize
from column_mapper.steps.exact_match import exact_match
from column_mapper.steps.fuzzy_match import fuzzy_match
from column_mapper.steps.llm_match import llm_match

logger = logging.getLogger(__name__)

# Lazy-loaded shared state
_registry: dict | None = None
_alias_index: dict[str, str] | None = None
_model = None
_registry_embeddings: dict | None = None
_llm_provider = None
_llm_provider_name: str | None = None


def _ensure_registry() -> tuple[dict, dict[str, str]]:
    """Load registry and alias index (cached after first call)."""
    global _registry, _alias_index
    if _registry is None:
        _registry = load_registry()
        _alias_index = build_alias_index(_registry)
    return _registry, _alias_index


def _ensure_embeddings(config: MappingConfig):
    """Load embedding model and registry vectors (lazy, cached)."""
    global _model, _registry_embeddings
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            from column_mapper.steps.embedding_match import load_or_build_embeddings

            _model = SentenceTransformer(config.embedding_model)
            registry, _ = _ensure_registry()
            _registry_embeddings = load_or_build_embeddings(registry, _model)
        except ImportError:
            logger.warning(
                "sentence-transformers not installed. "
                "Install with: pip install -e '.[embedding]'"
            )
            return None, None
    return _model, _registry_embeddings


def _ensure_llm_provider(config: MappingConfig):
    """Lazy-init the LLM provider (cached by provider name)."""
    global _llm_provider, _llm_provider_name

    # Re-create if provider config changed
    if _llm_provider is not None and _llm_provider_name == config.llm_provider:
        return _llm_provider

    try:
        from column_mapper.llm.factory import get_llm_provider

        _llm_provider = get_llm_provider(
            config.llm_provider,
            model=config.llm_model,
            ollama_host=config.ollama_host,
            gemini_api_key=config.gemini_api_key,
            claude_api_key=config.claude_api_key,
        )
        _llm_provider_name = config.llm_provider
    except (ValueError, ImportError) as exc:
        logger.warning("Failed to init LLM provider: %s", exc)
        _llm_provider = None
        _llm_provider_name = None

    return _llm_provider


# ---------------------------------------------------------------------------
# Main orchestrator
# ---------------------------------------------------------------------------

def map_column(
    col_name: str,
    sample_values: list[str] | None = None,
    config: MappingConfig = DEFAULT_CONFIG,
) -> ColumnMapping:
    """Map a single column name through the matching pipeline.

    Runs enabled methods in order, stopping at the first confident match.
    The ``config.enabled_methods`` list controls which steps run and in
    what order.  Normalize is always applied first (preprocessing).

    Pipeline steps (if enabled):
        1. exact  — O(1) alias lookup (confidence=1.0)
        2. fuzzy  — rapidfuzz WRatio (confidence=score/100)
        3. embedding — cosine similarity (if sentence-transformers installed)
        4. llm — LLM classification via configured provider

    Args:
        col_name: Raw column name string.
        sample_values: Optional sample values from the column.
        config: Pipeline configuration (thresholds, enabled methods, etc.).

    Returns:
        ColumnMapping with the best match result.
    """
    sample_values = sample_values or []
    registry, alias_index = _ensure_registry()

    # Always normalize first
    norm = normalize(col_name)

    embedding_candidate = None

    for method in config.enabled_methods:

        # --- Exact match ---
        if method == "exact":
            result = exact_match(norm, alias_index)
            if result:
                result.original_name = col_name
                return result

        # --- Fuzzy match ---
        elif method == "fuzzy":
            result = fuzzy_match(
                norm,
                alias_index,
                threshold=config.fuzzy_threshold,
                top_k=config.top_k,
            )
            if result:
                result.original_name = col_name
                return result

        # --- Embedding similarity ---
        elif method == "embedding":
            model, embeddings = _ensure_embeddings(config)
            if model is not None and embeddings is not None:
                from column_mapper.steps.embedding_match import (
                    embedding_match as _embedding_match,
                )

                result = _embedding_match(
                    col_name,
                    sample_values,
                    embeddings,
                    model,
                    high_threshold=config.embedding_high_threshold,
                    low_threshold=config.embedding_low_threshold,
                    top_k=config.top_k,
                )
                if result and result.confidence >= config.embedding_high_threshold:
                    return result
                # Keep as candidate if above low threshold
                if result:
                    embedding_candidate = result

        # --- LLM match ---
        elif method == "llm":
            provider = _ensure_llm_provider(config)
            result = llm_match(col_name, sample_values, registry, provider=provider)
            if result:
                return result

    # Return embedding candidate if we had one (lower confidence)
    if embedding_candidate is not None:
        return embedding_candidate

    # Unknown
    unknown = ColumnMapping(
        original_name=col_name,
        canonical_name=None,
        confidence=0.0,
        match_method="unknown",
        match_detail="no match found",
    )
    _save_unknown(unknown)
    return unknown


# ---------------------------------------------------------------------------
# Batch processing
# ---------------------------------------------------------------------------

def map_dataframe(
    df: pd.DataFrame,
    config: MappingConfig = DEFAULT_CONFIG,
) -> list[ColumnMapping]:
    """Map all columns of a DataFrame through the matching pipeline.

    Extracts sample values from each column for context.

    Args:
        df: Input DataFrame.
        config: Pipeline configuration.

    Returns:
        List of ColumnMapping, one per column in df.columns order.
    """
    results: list[ColumnMapping] = []

    for col in df.columns:
        sample_values = (
            df[col].dropna().astype(str).head(config.sample_size).tolist()
        )
        result = map_column(col, sample_values, config)
        results.append(result)

    # Override with compound name detection
    name_overrides = detect_name_columns(df, results)
    if name_overrides:
        override_map = {r.original_name: r for r in name_overrides}
        results = [
            override_map.get(r.original_name, r) for r in results
        ]

    return results


# ---------------------------------------------------------------------------
# Compound name detection
# ---------------------------------------------------------------------------

_NAME_INDICATORS_TH = {"ชื่อ", "นามสกุล", "สกุล", "ชื่อจริง", "ชื่อนามสกุล"}
_NAME_INDICATORS_EN = {"name", "firstname", "lastname", "fullname", "fname", "lname", "surname"}


def _is_name_related(col_name: str) -> bool:
    """Check if a column name looks name-related."""
    norm = normalize(col_name)
    all_indicators = _NAME_INDICATORS_TH | _NAME_INDICATORS_EN
    return any(ind in norm for ind in all_indicators)


def detect_name_columns(
    df: pd.DataFrame,
    current_mappings: list[ColumnMapping] | None = None,
) -> list[ColumnMapping]:
    """Detect and classify name-related columns.

    Disambiguates between:
    - Single column containing full name (FULLNAME, is_compound=True)
    - Separate FIRSTNAME and LASTNAME columns

    Uses column count context + value-level word count.

    Args:
        df: DataFrame to analyze.
        current_mappings: Existing mappings for context.

    Returns:
        List of overriding ColumnMapping for name columns, or empty list.
    """
    name_cols = [c for c in df.columns if _is_name_related(c)]

    if not name_cols:
        return []

    if len(name_cols) == 1:
        col = name_cols[0]
        samples = df[col].dropna().astype(str).head(10).tolist()
        return [_classify_single_name_column(col, samples)]

    if len(name_cols) >= 2:
        return _assign_name_pair(name_cols, df)

    return []


def _classify_single_name_column(
    col_name: str,
    samples: list[str],
) -> ColumnMapping:
    """Classify a single name column as FULLNAME or FIRSTNAME/LASTNAME.

    If average word count > 1.5 → FULLNAME (compound).
    Otherwise → FIRSTNAME or LASTNAME based on column name keywords.
    """
    word_counts = [len(s.split()) for s in samples if s.strip()]
    avg_words = mean(word_counts) if word_counts else 1.0

    if avg_words > 1.5:
        return ColumnMapping(
            original_name=col_name,
            canonical_name="FULLNAME",
            confidence=0.85,
            match_method="compound_detection",
            match_detail=f"single name column, avg {avg_words:.1f} words/value → FULLNAME",
            is_compound=True,
            compound_hint=["FIRSTNAME", "LASTNAME"],
        )

    # Single-word values — check column name
    norm = normalize(col_name)
    if any(kw in norm for kw in ("นามสกุล", "สกุล", "lastname", "lname", "surname")):
        canonical = "LASTNAME"
    else:
        canonical = "FIRSTNAME"

    return ColumnMapping(
        original_name=col_name,
        canonical_name=canonical,
        confidence=0.80,
        match_method="compound_detection",
        match_detail=f"single name column, avg {avg_words:.1f} words/value, keyword → {canonical}",
    )


def _assign_name_pair(
    name_cols: list[str],
    df: pd.DataFrame,
) -> list[ColumnMapping]:
    """Assign FIRSTNAME and LASTNAME to a pair of name columns."""
    results = []
    for col in name_cols:
        norm = normalize(col)
        if any(kw in norm for kw in ("นามสกุล", "สกุล", "lastname", "lname", "surname")):
            canonical = "LASTNAME"
        elif any(kw in norm for kw in ("ชื่อ", "ชื่อจริง", "firstname", "fname")):
            canonical = "FIRSTNAME"
        else:
            # Ambiguous — check values
            samples = df[col].dropna().astype(str).head(10).tolist()
            word_counts = [len(s.split()) for s in samples if s.strip()]
            avg_words = mean(word_counts) if word_counts else 1.0
            canonical = "FULLNAME" if avg_words > 1.5 else "FIRSTNAME"

        results.append(ColumnMapping(
            original_name=col,
            canonical_name=canonical,
            confidence=0.80,
            match_method="compound_detection",
            match_detail=f"name pair assignment → {canonical}",
        ))

    return results


# ---------------------------------------------------------------------------
# Feedback loop
# ---------------------------------------------------------------------------

def confirm_mapping(
    original: str,
    canonical: str,
    registry_path: str | Path | None = None,
) -> None:
    """Confirm an unknown/candidate mapping and persist it to the registry.

    Appends the original column name (normalized) as a new alias
    under the specified canonical entry in registry.yaml.

    Args:
        original: Raw column name to add as alias.
        canonical: Canonical name to add it under.
        registry_path: Path to registry.yaml. Defaults to bundled file.
    """
    import yaml

    if registry_path is None:
        registry_path = Path(__file__).parent / "registry.yaml"
    registry_path = Path(registry_path)

    with open(registry_path, encoding="utf-8") as f:
        registry = yaml.safe_load(f)

    if canonical not in registry:
        raise ValueError(f"Unknown canonical name: {canonical}")

    norm = normalize(original)
    aliases = registry[canonical].get("aliases", [])
    if norm not in aliases:
        aliases.append(norm)
        registry[canonical]["aliases"] = aliases

        with open(registry_path, "w", encoding="utf-8") as f:
            yaml.dump(registry, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

        logger.info("Added alias '%s' → '%s' in registry", norm, canonical)

    # Invalidate cached state so next call picks up changes
    global _registry, _alias_index, _registry_embeddings
    _registry = None
    _alias_index = None
    _registry_embeddings = None


# ---------------------------------------------------------------------------
# Review queue
# ---------------------------------------------------------------------------

def _save_unknown(
    mapping: ColumnMapping,
    queue_path: str | Path | None = None,
) -> None:
    """Append an unknown mapping to the review queue JSONL file."""
    if queue_path is None:
        queue_path = Path(__file__).parent / "review_queue.jsonl"

    entry = {
        "original_name": mapping.original_name,
        "match_detail": mapping.match_detail,
        "candidates": mapping.candidates,
    }

    with open(queue_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
