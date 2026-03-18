# Phase 3: Orchestrator, Batch Processing & Feedback Loop

## Goal

Wire all steps into the main orchestrator, add batch DataFrame processing, compound name detection, and feedback loop.

## Dependency

Phase 2 complete (all steps implemented).

---

## Files to Create / Modify

### 1. `column_mapper/mapper.py`

#### `map_column()` — Main Orchestrator

```python
def map_column(
    col_name: str,
    sample_values: list[str] = None,
    config: MappingConfig = DEFAULT_CONFIG,
    alias_index: dict = None,
    registry_embeddings: dict = None,
    model: SentenceTransformer = None
) -> ColumnMapping:
    """
    Runs pipeline in order:
      1. normalize
      2. exact_match  → if hit, return (confidence=1.0)
      3. fuzzy_match  → if hit, return (confidence=score/100)
      4. embedding    → if high, return; if low, keep as candidate
      5. llm          → if enabled, try Ollama
      6. unknown      → return with canonical_name=None
    
    Stops at first confident match.
    """
```

#### `map_dataframe()` — Batch Processing

```python
def map_dataframe(
    df: pd.DataFrame,
    config: MappingConfig = DEFAULT_CONFIG
) -> list[ColumnMapping]:
    """
    For each column:
      - sample_values = df[col].dropna().astype(str).head(config.sample_size).tolist()
      - result = map_column(col, sample_values, config)
    
    Initializes shared resources once (alias_index, embeddings, model).
    Returns list of ColumnMapping, one per column.
    """
```

#### `detect_name_columns()` — Compound Name Detection

```python
def detect_name_columns(df: pd.DataFrame) -> list[ColumnMapping]:
    """
    Special handling for name-related columns:
    
    Step 1: Find name-related columns (ชื่อ, นามสกุล, name, etc.)
    Step 2: If only 1 name column → check sample values:
            - avg word count > 1.5 → FULLNAME (is_compound=True)
            - else → FIRSTNAME or LASTNAME based on column name
    Step 3: If 2+ name columns → assign FIRSTNAME + LASTNAME pair
    """
```

#### `confirm_mapping()` — Feedback Loop

```python
def confirm_mapping(
    original: str,
    canonical: str,
    registry_path: str = None
) -> None:
    """
    Human confirms a mapping:
    1. Normalize original
    2. Append to registry.yaml under canonical's aliases
    3. Rebuild alias_index (exact/fuzzy improves)
    4. Optionally rebuild embeddings cache
    """
```

#### `save_unknown()` — Review Queue

```python
def save_unknown(mapping: ColumnMapping, queue_path: str = "review_queue.jsonl"):
    """Append unknown mapping to JSONL for human review."""
```

---

## Flow Diagram

```mermaid
flowchart TD
    A[map_dataframe] --> B[For each column]
    B --> C[map_column]
    C --> D[normalize]
    D --> E{exact_match?}
    E -->|hit| R[Return ColumnMapping]
    E -->|miss| F{fuzzy_match?}
    F -->|hit| R
    F -->|miss| G{embedding_match?}
    G -->|confident| R
    G -->|candidate| H{use_llm?}
    G -->|miss| H
    H -->|yes| I[llm_match]
    H -->|no| J[unknown]
    I -->|hit| R
    I -->|miss| J
    J --> K[save_unknown]
    K --> R

    A --> L[detect_name_columns]
    L --> M[Override name mappings]
```

---

## Acceptance Criteria

- [ ] `map_column("เลขบัตรประชาชน")` returns CID via exact match
- [ ] `map_column("เลขบัตรประชน")` returns CID via fuzzy match
- [ ] `map_column("xyz_unknown_col")` returns `canonical_name=None, match_method="unknown"`
- [ ] `map_dataframe(df)` processes all columns, returns correct list
- [ ] Compound name detection works for single vs split name columns
- [ ] `confirm_mapping()` persists new alias to registry.yaml
- [ ] Unknown mappings saved to `review_queue.jsonl`
