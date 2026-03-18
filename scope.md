# Column Mapping System — Detailed Plan

## Overview

A hybrid matching pipeline that maps arbitrary column names (Thai/English/mixed) to a standard canonical schema. Returns a structured mapping result per column, which downstream modules use for sensitivity tagging and data quality checks.

---

## Return Structure

Every column goes through the pipeline and returns:

```python
@dataclass
class ColumnMapping:
    original_name: str          # raw input column name
    canonical_name: str | None  # matched standard name, None if unknown
    confidence: float           # 0.0 – 1.0
    match_method: str           # "exact" | "fuzzy" | "embedding" | "llm" | "unknown"
    match_detail: str           # human-readable reason / matched alias
    is_compound: bool           # True if column likely contains multiple fields
    compound_hint: list[str]    # e.g. ["FIRSTNAME", "LASTNAME"] if compound
    candidates: list[dict]      # top-k alternatives with scores (for audit)
```

### Example Output

```python
ColumnMapping(
    original_name="เลขบัตรประชน",
    canonical_name="CID",
    confidence=0.91,
    match_method="fuzzy",
    match_detail="fuzzy match alias 'เลขบัตรประชาชน' score=91",
    is_compound=False,
    compound_hint=[],
    candidates=[{"name": "CID", "score": 0.91}, {"name": "FIRSTNAME", "score": 0.12}]
)
```

---

## Canonical Column Registry

Central definition file (`registry.yaml` or `registry.py`). Each entry has:

```yaml
CID:
  description: "Thai citizen national ID number (13 digits)"
  aliases:
    - บัตรประชาชน
    - เลขบัตรประชาชน
    - เลขบัตรประชน        # common typo
    - เลขประจำตัวประชาชน
    - citizen_id
    - national_id
    - nationalid
    - id_card
    - cid
  sample_pattern: "^\d{13}$"   # optional regex for value-level validation
  sensitive: true
  hash_method: sha256
```

Full registry for the columns in scope:

| Canonical               | Description           | Key Thai Aliases           | Key English Aliases                            |
| ----------------------- | --------------------- | -------------------------- | ---------------------------------------------- |
| `CID`                   | Citizen ID (13-digit) | บัตรประชาชน, เลขบัตรประชาชน  | national_id, citizen_id                        |
| `FIRSTNAME`             | First name only       | ชื่อ, ชื่อจริง                  | firstname, first_name, fname                   |
| `LASTNAME`              | Last name only        | นามสกุล, สกุล                | lastname, last_name, lname, surname            |
| `FULLNAME`              | Combined full name    | ชื่อ-นามสกุล, ชื่อนามสกุล        | fullname, full_name, name                      |
| `ADDR_HOUSE_NO`         | House number          | บ้านเลขที่                    | house_no, home_add_house_no, curr_add_house_no |
| `ADDR_VILLAGE`          | Village / Moo         | หมู่บ้าน, หมู่                  | village, home_add_village, moo                 |
| `ADDR_ALLEY`            | Alley / Trok          | ตรอก                       | alley, trok                                    |
| `ADDR_LANE`             | Lane / Soi            | ซอย                        | lane, soi                                      |
| `ADDR_ROAD`             | Road / Street         | ถนน                        | road, street                                   |
| `ADDR_SUBDISTRICT`      | Subdistrict name      | ตำบล, แขวง                  | subdistrict, subdistrictname, tambon, khwaeng  |
| `ADDR_SUBDISTRICT_CODE` | Subdistrict code      | รหัสตำบล                     | subdistrict_code                               |
| `ADDR_DISTRICT`         | District name         | อำเภอ, เขต                  | district, amphoe                               |
| `ADDR_DISTRICT_CODE`    | District code         | รหัสอำเภอ                    | district_code, amphoe_code                     |
| `ADDR_PROVINCE`         | Province name         | จังหวัด                      | province, changwat, homeprovince               |
| `ADDR_POSTCODE`         | Postal code           | รหัสไปรษณีย์, รหัสไปรษณี        | postcode, zipcode, postal_code                 |
| `ORG_NAME`              | Organization name     | หน่วยงานที่ให้บริการ, ชื่อหน่วยงาน | officename, bureauname                         |
| `ORG_CODE`              | Organization code     | รหัสหน่วยงาน                 | officecode, departmentname, org_code           |
| `DATE`                  | Generic date field    | วันที่                        | date, approvedate, deliverdate, trackingdate   |

---

## Special Case: Name Compound Detection

`ชื่อ นามสกุล` is ambiguous — it could be one column containing full name, or a column header label applied to two separate columns. Detection logic:

### Step 1 — Check column count context

```python
def detect_name_columns(df: pd.DataFrame) -> dict:
    """
    Look at nearby columns to infer if name is split or combined.
    """
    name_cols = [c for c in df.columns if is_name_related(c)]
    
    if len(name_cols) == 1:
        # Probably FULLNAME — check sample values
        sample = df[name_cols[0]].dropna().head(10).tolist()
        return classify_name_column(name_cols[0], sample)
    
    if len(name_cols) >= 2:
        # Likely FIRSTNAME + LASTNAME — check which is which
        return assign_name_pair(name_cols, df)
```

### Step 2 — Value-level check

```python
def classify_name_column(col_name: str, samples: list[str]) -> ColumnMapping:
    """
    If sample values contain spaces → likely FULLNAME
    If sample values are single words → likely FIRSTNAME or LASTNAME
    """
    avg_word_count = mean(len(s.split()) for s in samples if s)
    
    if avg_word_count > 1.5:
        return ColumnMapping(canonical_name="FULLNAME", is_compound=True,
                             compound_hint=["FIRSTNAME", "LASTNAME"], ...)
    else:
        # Disambiguate FIRSTNAME vs LASTNAME using column name
        # "ชื่อ" alone → FIRSTNAME, "นามสกุล" → LASTNAME
        ...
```

### Step 3 — LLM fallback for ambiguous cases

Send column name + 5 sample values to local Ollama to classify.

---

## Matching Pipeline

### Architecture

```
Input: column_name (str), sample_values (list, optional)
         │
         ▼
┌─────────────────────────────┐
│  Step 1: Normalize          │  lowercase, strip, remove special chars
└────────────┬────────────────┘
             │
             ▼
┌─────────────────────────────┐
│  Step 2: Exact Match        │  O(1) dict lookup against all aliases
└────────────┬────────────────┘
             │ miss
             ▼
┌─────────────────────────────┐
│  Step 3: Fuzzy Match        │  rapidfuzz against alias list
│  threshold: score ≥ 85      │  catches typos same-language
└────────────┬────────────────┘
             │ miss
             ▼
┌─────────────────────────────┐
│  Step 4: Embedding Sim      │  multilingual sentence-transformers
│  embed(col + samples)       │  cosine vs registry vectors
│  ≥ 0.80 → confident        │  pre-built, cached to disk
│  0.60–0.79 → candidate     │
└────────────┬────────────────┘
             │ miss or low confidence
             ▼
┌─────────────────────────────┐
│  Step 5: LLM (Ollama)       │  local model, structured prompt
│  last resort                │  returns canonical name or UNKNOWN
└────────────┬────────────────┘
             │
             ▼
┌─────────────────────────────┐
│  Step 6: Unknown            │  flag for human review
│  save to review queue       │  confirmed → append to alias dict
└─────────────────────────────┘
```

---

## Step-by-Step Function Signatures

### Step 1: Normalize

```python
def normalize(text: str) -> str:
    """
    - lowercase
    - strip whitespace
    - remove underscores, hyphens (optional, configurable)
    - unicode normalize (NFKC for Thai)
    """
```

### Step 2: Exact Match

```python
def exact_match(normalized: str, alias_index: dict[str, str]) -> ColumnMapping | None:
    """
    alias_index: flat dict { alias_normalized → canonical_name }
    Built once at startup from registry.
    Returns ColumnMapping with confidence=1.0 or None.
    """
```

### Step 3: Fuzzy Match

```python
def fuzzy_match(
    normalized: str,
    alias_index: dict[str, str],
    threshold: int = 85
) -> ColumnMapping | None:
    """
    Uses rapidfuzz.process.extractOne against all alias keys.
    Returns best match if score >= threshold, else None.
    confidence = score / 100
    """
```

> **Why fuzzy works here**: `เลขบัตรประชน` vs `เลขบัตรประชาชน` → score ~91
> Fuzzy works within same language. Cross-language (Thai→English) handled by embedding.

### Step 4: Embedding Similarity

```python
def embedding_match(
    col_name: str,
    sample_values: list[str],
    registry_embeddings: dict[str, np.ndarray],   # canonical → vector
    model: SentenceTransformer,
    high_threshold: float = 0.80,
    low_threshold: float = 0.60
) -> ColumnMapping | None:
    """
    1. Build query: f"column: {col_name} | samples: {', '.join(samples[:5])}"
    2. Embed query
    3. Cosine similarity vs all registry vectors
    4. Return top match if above high_threshold
       Return as candidate (confidence < 0.8) if above low_threshold
       Return None below low_threshold
    """
```

**Registry embedding build** (run once, cache):

```python
def build_registry_embeddings(registry: dict, model: SentenceTransformer) -> dict[str, np.ndarray]:
    """
    For each canonical:
        repr = f"{canonical}: {description} | also known as: {', '.join(aliases)}"
        vector = model.encode(repr)
    Save to embeddings.npy / embeddings.json
    """
```

**Recommended model**: `paraphrase-multilingual-MiniLM-L12-v2`
- 50+ languages including Thai
- ~120MB, CPU-friendly
- Install: `pip install sentence-transformers`

### Step 5: LLM Match (Ollama)

```python
def llm_match(
    col_name: str,
    sample_values: list[str],
    registry: dict,
    ollama_model: str = "llama3.2"  # or typhoon2 for Thai
) -> ColumnMapping | None:
    """
    Prompt: structured, asks for canonical name or UNKNOWN
    Parse response → ColumnMapping with confidence=0.70 (LLM estimate)
    """
```

**Prompt template**:

```
You are a data schema expert. Map the given column to one of these standard names.

Standard columns:
- CID: Thai citizen national ID (13 digits)
- FIRSTNAME: person first name only
- LASTNAME: person last name only
- FULLNAME: combined first + last name
- ADDR_HOUSE_NO: house number
- ADDR_VILLAGE: village/moo
- ADDR_ALLEY: alley/trok
- ADDR_LANE: lane/soi
- ADDR_ROAD: road/street
- ADDR_SUBDISTRICT: subdistrict/tambon/khwaeng name
- ADDR_SUBDISTRICT_CODE: subdistrict code
- ADDR_DISTRICT: district/amphoe name
- ADDR_DISTRICT_CODE: district code
- ADDR_PROVINCE: province/changwat name
- ADDR_POSTCODE: postal/zip code
- ORG_NAME: organization name
- ORG_CODE: organization code
- DATE: any date field

Column name: "{col_name}"
Sample values: {sample_values}

Reply with ONLY the canonical name (e.g. CID) or UNKNOWN. No explanation.
```

### Step 6: Main Orchestrator

```python
def map_column(
    col_name: str,
    sample_values: list[str] = None,
    config: MappingConfig = DEFAULT_CONFIG
) -> ColumnMapping:
    """
    Runs steps 1-5 in order.
    Stops at first confident match.
    Returns ColumnMapping with method, confidence, candidates.
    """
    
    norm = normalize(col_name)
    
    result = exact_match(norm, alias_index)
    if result: return result
    
    result = fuzzy_match(norm, alias_index, threshold=config.fuzzy_threshold)
    if result: return result
    
    if config.use_embedding:
        result = embedding_match(col_name, sample_values or [], ...)
        if result and result.confidence >= config.embedding_high_threshold:
            return result
    
    if config.use_llm:
        result = llm_match(col_name, sample_values or [], ...)
        if result: return result
    
    return ColumnMapping(
        original_name=col_name,
        canonical_name=None,
        confidence=0.0,
        match_method="unknown",
        match_detail="no match found",
        ...
    )
```

---

## Batch Processing

```python
def map_dataframe(df: pd.DataFrame, config: MappingConfig) -> list[ColumnMapping]:
    """
    For each column in df:
        sample_values = df[col].dropna().astype(str).head(10).tolist()
        result = map_column(col, sample_values, config)
    Returns list of ColumnMapping, one per column.
    """
```

---

## Feedback Loop

```python
def confirm_mapping(original: str, canonical: str, registry_path: str):
    """
    Human confirms an unknown/candidate mapping.
    Appends original (normalized) to registry aliases.
    Rebuilds alias_index and re-caches embeddings.
    """
```

Every confirmed mapping improves exact/fuzzy match for future runs → LLM calls decrease over time.

---

## File Structure

```
column_mapper/
├── registry.yaml              # canonical definitions + aliases
├── embeddings_cache.npy       # pre-built registry vectors
├── review_queue.jsonl         # unknowns pending human review
├── mapper.py                  # main orchestrator
├── steps/
│   ├── normalize.py
│   ├── exact_match.py
│   ├── fuzzy_match.py
│   ├── embedding_match.py
│   └── llm_match.py
├── registry.py                # load + index registry.yaml
└── config.py                  # thresholds, model names, flags
```

---

## Configuration

```python
@dataclass
class MappingConfig:
    fuzzy_threshold: int = 85
    embedding_high_threshold: float = 0.80
    embedding_low_threshold: float = 0.60
    use_embedding: bool = True
    use_llm: bool = True
    embedding_model: str = "paraphrase-multilingual-MiniLM-L12-v2"
    ollama_model: str = "llama3.2"          # or "typhoon2" for better Thai
    ollama_host: str = "http://localhost:11434"
    sample_size: int = 10                   # rows to sample per column
```

---

## What Comes Next (Out of Scope Here)

Once `ColumnMapping` list is returned, downstream modules can:

1. **Sensitivity tagging** — lookup `canonical_name` in registry → `sensitive: true/false`, `hash_method`
2. **Data quality checks** — use `sample_pattern` regex from registry to validate values
3. **Transformation** — rename columns using `original_name → canonical_name` mapping
4. **Report generation** — audit trail using `match_method` + `confidence` per column