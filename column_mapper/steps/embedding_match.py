"""Step 4: Embedding similarity using multilingual sentence-transformers."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

from column_mapper.models import ColumnMapping

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Registry embedding build / cache
# ---------------------------------------------------------------------------

def build_registry_embeddings(
    registry: dict,
    model: "SentenceTransformer",
) -> dict[str, np.ndarray]:
    """Build embedding vectors for each canonical column in the registry.

    For each canonical entry, constructs a text representation:
        "{canonical}: {description} | also known as: {alias1, alias2, ...}"
    and encodes it with the sentence-transformer model.

    Args:
        registry: Parsed registry dict from load_registry().
        model: Loaded SentenceTransformer model.

    Returns:
        Dict mapping canonical name → embedding vector (np.ndarray).
    """
    embeddings: dict[str, np.ndarray] = {}
    for canonical, entry in registry.items():
        description = entry.get("description", "")
        aliases = entry.get("aliases", [])
        repr_text = (
            f"{canonical}: {description} | "
            f"also known as: {', '.join(str(a) for a in aliases)}"
        )
        vec = model.encode(repr_text, convert_to_numpy=True)
        embeddings[canonical] = vec
    return embeddings


def save_embeddings(
    embeddings: dict[str, np.ndarray],
    cache_dir: str | Path,
) -> None:
    """Save embeddings to disk as .npy + .json manifest.

    Args:
        embeddings: Dict of canonical → vector.
        cache_dir: Directory to save files in.
    """
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)

    names = list(embeddings.keys())
    vectors = np.array([embeddings[n] for n in names])

    np.save(cache_dir / "embeddings_cache.npy", vectors)
    with open(cache_dir / "embeddings_manifest.json", "w", encoding="utf-8") as f:
        json.dump(names, f, ensure_ascii=False)

    logger.info("Saved %d embedding vectors to %s", len(names), cache_dir)


def load_embeddings(cache_dir: str | Path) -> dict[str, np.ndarray] | None:
    """Load cached embeddings from disk.

    Args:
        cache_dir: Directory containing embeddings_cache.npy and manifest.

    Returns:
        Dict of canonical → vector, or None if cache doesn't exist.
    """
    cache_dir = Path(cache_dir)
    npy_path = cache_dir / "embeddings_cache.npy"
    manifest_path = cache_dir / "embeddings_manifest.json"

    if not npy_path.exists() or not manifest_path.exists():
        return None

    vectors = np.load(npy_path)
    with open(manifest_path, encoding="utf-8") as f:
        names = json.load(f)

    if len(names) != len(vectors):
        logger.warning("Embedding cache mismatch: %d names vs %d vectors", len(names), len(vectors))
        return None

    return {name: vec for name, vec in zip(names, vectors)}


def load_or_build_embeddings(
    registry: dict,
    model: "SentenceTransformer",
    cache_dir: str | Path | None = None,
) -> dict[str, np.ndarray]:
    """Load embeddings from cache, or build and save them.

    Args:
        registry: Parsed registry dict.
        model: SentenceTransformer model.
        cache_dir: Directory for cache files. If None, uses column_mapper/ dir.

    Returns:
        Dict of canonical → embedding vector.
    """
    if cache_dir is None:
        cache_dir = Path(__file__).parent.parent  # column_mapper/
    cache_dir = Path(cache_dir)

    cached = load_embeddings(cache_dir)
    if cached is not None:
        # Verify all registry keys are in cache
        missing = set(registry.keys()) - set(cached.keys())
        if not missing:
            logger.info("Loaded %d embeddings from cache", len(cached))
            return cached
        logger.info("Cache missing %d entries, rebuilding...", len(missing))

    embeddings = build_registry_embeddings(registry, model)
    save_embeddings(embeddings, cache_dir)
    return embeddings


# ---------------------------------------------------------------------------
# Embedding match
# ---------------------------------------------------------------------------

def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two vectors."""
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def embedding_match(
    col_name: str,
    sample_values: list[str],
    registry_embeddings: dict[str, np.ndarray],
    model: "SentenceTransformer",
    high_threshold: float = 0.80,
    low_threshold: float = 0.60,
    top_k: int = 3,
) -> ColumnMapping | None:
    """Match a column using embedding cosine similarity.

    Builds a query string from the column name and sample values,
    encodes it, and compares against all registry embeddings.

    Args:
        col_name: Original (un-normalized) column name.
        sample_values: Sample values from the column (up to 5 used).
        registry_embeddings: Dict of canonical → embedding vector.
        model: SentenceTransformer model.
        high_threshold: Cosine similarity >= this → confident match.
        low_threshold: Cosine similarity >= this → candidate (lower confidence).
        top_k: Number of candidates to return.

    Returns:
        ColumnMapping if similarity >= low_threshold, None otherwise.
        confidence reflects the actual cosine similarity score.
    """
    if not registry_embeddings:
        return None

    # Build query representation
    samples_str = ", ".join(str(v) for v in sample_values[:5])
    if samples_str:
        query = f"column: {col_name} | samples: {samples_str}"
    else:
        query = f"column: {col_name}"

    query_vec = model.encode(query, convert_to_numpy=True)

    # Compute similarities
    similarities: list[tuple[str, float]] = []
    for canonical, reg_vec in registry_embeddings.items():
        sim = _cosine_similarity(query_vec, reg_vec)
        similarities.append((canonical, sim))

    # Sort descending
    similarities.sort(key=lambda x: x[1], reverse=True)

    # Build candidates
    candidates = [
        {"name": name, "score": round(sim, 4)}
        for name, sim in similarities[:top_k]
    ]

    best_name, best_sim = similarities[0]

    if best_sim < low_threshold:
        return None

    return ColumnMapping(
        original_name=col_name,
        canonical_name=best_name,
        confidence=round(best_sim, 4),
        match_method="embedding",
        match_detail=f"embedding cosine similarity={best_sim:.4f}",
        candidates=candidates,
    )
