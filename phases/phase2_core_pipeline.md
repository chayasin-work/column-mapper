# Phase 2: Core Matching Pipeline (Steps 1–4)

## Goal

Implement the four matching steps: normalize → exact → fuzzy → embedding.

## Dependency

Phase 1 complete (models, config, registry available).

---

## Files to Create

### 1. `column_mapper/steps/__init__.py`

Empty init for the steps package.

### 2. `column_mapper/steps/normalize.py`

```python
def normalize(text: str) -> str:
    """
    1. Unicode NFKC normalization (critical for Thai)
    2. Lowercase
    3. Strip whitespace
    4. Remove underscores, hyphens (configurable)
    5. Collapse multiple spaces
    """
```

Key edge cases:
- Thai vowels/tone marks that look similar but have different codepoints
- Mixed Thai-English strings (e.g., `"CID_เลขบัตร"`)

### 3. `column_mapper/steps/exact_match.py`

```python
def exact_match(normalized: str, alias_index: dict[str, str]) -> ColumnMapping | None:
    """
    O(1) dict lookup.
    Returns ColumnMapping with confidence=1.0, match_method="exact".
    Returns None if not found.
    """
```

### 4. `column_mapper/steps/fuzzy_match.py`

```python
def fuzzy_match(
    normalized: str,
    alias_index: dict[str, str],
    threshold: int = 85,
    top_k: int = 3
) -> ColumnMapping | None:
    """
    Uses rapidfuzz.process.extractOne (WRatio scorer).
    Returns best match if score >= threshold.
    Populates candidates with top-k alternatives.
    confidence = score / 100
    """
```

Why WRatio:
- Handles partial matches and token reordering
- Good for Thai typos within same language

### 5. `column_mapper/steps/embedding_match.py`

```python
def build_registry_embeddings(
    registry: dict,
    model: SentenceTransformer
) -> dict[str, np.ndarray]:
    """
    For each canonical:
        repr = f"{canonical}: {description} | also known as: {', '.join(aliases)}"
        vector = model.encode(repr)
    Saves to embeddings_cache.npy for reuse.
    """

def load_or_build_embeddings(
    registry: dict,
    model: SentenceTransformer,
    cache_path: str
) -> dict[str, np.ndarray]:
    """Load from cache if exists, else build and save."""

def embedding_match(
    col_name: str,
    sample_values: list[str],
    registry_embeddings: dict[str, np.ndarray],
    model: SentenceTransformer,
    high_threshold: float = 0.80,
    low_threshold: float = 0.60,
    top_k: int = 3
) -> ColumnMapping | None:
    """
    1. Build query string: f"column: {col_name} | samples: {samples}"
    2. Encode query
    3. Cosine similarity vs all registry vectors
    4. >= high → confident match
       >= low  → candidate (lower confidence)
       < low   → None
    """
```

Model: `paraphrase-multilingual-MiniLM-L12-v2` (~120MB, CPU-friendly, 50+ languages incl. Thai).

### 6. `column_mapper/steps/llm_match.py` (Stub)

```python
def llm_match(col_name, sample_values, registry, ollama_model="llama3.2"):
    """Placeholder — returns None. Ollama integration deferred."""
    return None
```

---

## Acceptance Criteria

- [ ] `normalize()` handles Thai NFKC, mixed text, empty strings
- [ ] `exact_match()` finds all aliases from registry
- [ ] `fuzzy_match()` catches `เลขบัตรประชน` → CID (score ~91)
- [ ] `fuzzy_match()` returns None for clearly unrelated strings
- [ ] `embedding_match()` resolves cross-language (Thai col name → English canonical)
- [ ] Embedding cache builds and loads correctly
