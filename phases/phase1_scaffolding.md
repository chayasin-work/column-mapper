# Phase 1: Project Scaffolding & Registry

## Goal

Set up the project structure, dependencies, data models, and canonical column registry.

## Dependency

None — this is the foundation all other phases build on.

---

## Files to Create

### 1. `pyproject.toml`

Project metadata and dependency management.

```toml
[project]
name = "bdi-column-mapping"
version = "0.1.0"
requires-python = ">=3.11"

dependencies = [
    "rapidfuzz>=3.0",
    "pyyaml>=6.0",
    "pandas>=2.0",
    "numpy>=1.24",
]

[project.optional-dependencies]
embedding = ["sentence-transformers>=2.2"]
dev = ["pytest>=7.0"]
```

### 2. `.gitignore`

Standard Python ignores + generated files:
- `embeddings_cache.npy`
- `review_queue.jsonl`
- `__pycache__/`, `.venv/`, `*.egg-info/`

### 3. `README.md`

Quick overview, install, usage example.

---

### 4. `column_mapper/__init__.py`

Public API exports:
- `map_column`, `map_dataframe`
- `ColumnMapping`, `MappingConfig`

### 5. `column_mapper/models.py`

```python
@dataclass
class ColumnMapping:
    original_name: str          # raw input column name
    canonical_name: str | None  # matched standard name, None if unknown
    confidence: float           # 0.0 – 1.0
    match_method: str           # "exact" | "fuzzy" | "embedding" | "llm" | "unknown"
    match_detail: str           # human-readable reason
    is_compound: bool           # True if column contains multiple fields
    compound_hint: list[str]    # e.g. ["FIRSTNAME", "LASTNAME"]
    candidates: list[dict]      # top-k alternatives with scores
```

### 6. `column_mapper/config.py`

```python
@dataclass
class MappingConfig:
    fuzzy_threshold: int = 85
    embedding_high_threshold: float = 0.80
    embedding_low_threshold: float = 0.60
    use_embedding: bool = True
    use_llm: bool = False              # ← deferred
    embedding_model: str = "paraphrase-multilingual-MiniLM-L12-v2"
    ollama_model: str = "llama3.2"
    ollama_host: str = "http://localhost:11434"
    sample_size: int = 10
```

### 7. `column_mapper/registry.yaml`

All 17 canonical columns. Example entry:

```yaml
CID:
  description: "Thai citizen national ID number (13 digits)"
  aliases:
    - บัตรประชาชน
    - เลขบัตรประชาชน
    - เลขบัตรประชน
    - เลขประจำตัวประชาชน
    - citizen_id
    - national_id
    - nationalid
    - id_card
    - cid
  sample_pattern: "^\\d{13}$"
  sensitive: true
  hash_method: sha256
```

Full list: CID, FIRSTNAME, LASTNAME, FULLNAME, ADDR_HOUSE_NO, ADDR_VILLAGE, ADDR_ALLEY, ADDR_LANE, ADDR_ROAD, ADDR_SUBDISTRICT, ADDR_SUBDISTRICT_CODE, ADDR_DISTRICT, ADDR_DISTRICT_CODE, ADDR_PROVINCE, ADDR_POSTCODE, ORG_NAME, ORG_CODE, DATE.

### 8. `column_mapper/registry.py`

Two functions:

```python
def load_registry(path: str = None) -> dict:
    """Load registry.yaml, return parsed dict."""

def build_alias_index(registry: dict) -> dict[str, str]:
    """
    Flatten all aliases → canonical.
    Keys are normalized (lowercase, stripped).
    Returns: {"บัตรประชาชน": "CID", "citizen_id": "CID", ...}
    """
```

---

## Acceptance Criteria

- [ ] `pip install -e .` succeeds
- [ ] `from column_mapper import ColumnMapping, MappingConfig` works
- [ ] Registry loads and alias index contains all aliases from scope
- [ ] `pytest tests/test_registry.py` — all 17 canonicals present, alias index correct
