# Phase 5: Testing & Verification

## Goal

Comprehensive test suite covering all steps and edge cases.

## Dependency

Phase 3 complete (full pipeline working).

---

## Test Files

### `tests/test_normalize.py`
- Thai NFKC normalization
- Lowercase + strip + separator removal
- Empty string, special characters
- Mixed Thai-English

### `tests/test_exact_match.py`
- Thai alias → correct canonical
- English alias → correct canonical
- Unknown string → None
- Case-insensitive match

### `tests/test_fuzzy_match.py`
- Typo correction: `เลขบัตรประชน` → CID (~91)
- Below-threshold → None
- Top-k candidates populated
- English typos

### `tests/test_embedding_match.py`
- Cross-language resolution (Thai → English canonical)
- High-confidence match ≥ 0.80
- Low-confidence candidate 0.60–0.79
- Cache load/save round-trip

### `tests/test_registry.py`
- YAML loads without error
- All 17 canonicals present
- Alias index flattened correctly
- Normalized keys in index

### `tests/test_mapper.py`
- End-to-end: exact match path
- End-to-end: fuzzy match path
- End-to-end: unknown path
- `map_dataframe()` batch correctness
- Compound name detection scenarios

---

## Run Command

```bash
pytest tests/ -v
```

## Edge Cases to Cover

| Input | Expected Canonical | Step |
|---|---|---|
| `บัตรประชาชน` | CID | exact |
| `เลขบัตรประชน` | CID | fuzzy |
| `citizen_id` | CID | exact |
| `CITIZEN_ID` | CID | exact (after normalize) |
| `ชื่อ` | FIRSTNAME | exact |
| `ชื่อ นามสกุล` (single col, multi-word values) | FULLNAME | compound detection |
| `xyz_random_col` | None | unknown |
| `จังหวัด` | ADDR_PROVINCE | exact |
| `province` | ADDR_PROVINCE | exact |
| `home_province` | ADDR_PROVINCE | fuzzy or embedding |
