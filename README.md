# BDI Column Mapping

A hybrid matching pipeline that maps arbitrary column names (Thai/English/mixed) to a standard canonical schema.

## Features

- **Exact match** — O(1) alias lookup
- **Fuzzy match** — catches typos via rapidfuzz (e.g. `เลขบัตรประชน` → CID)
- **Embedding similarity** — cross-language matching with multilingual sentence-transformers
- **LLM classification** — Ollama (local), Gemini API, Claude API
- **Compound name detection** — disambiguates FULLNAME vs FIRSTNAME+LASTNAME
- **Configurable pipeline** — enable/disable methods, adjust thresholds
- **`.env` support** — API keys and config from environment variables

## Install

```bash
# Core (exact + fuzzy matching)
pip install -e .

# With embedding support
pip install -e ".[embedding]"

# With a specific LLM provider
pip install -e ".[ollama]"    # Ollama (httpx)
pip install -e ".[gemini]"    # Google Gemini (google-genai)
pip install -e ".[claude]"    # Anthropic Claude (anthropic)

# Everything
pip install -e ".[all]"
```

## Quick Usage

```python
from column_mapper import map_column, map_dataframe, MappingConfig

# Default: exact + fuzzy + embedding
result = map_column("เลขบัตรประชาชน")
print(result.canonical_name)  # "CID"
print(result.confidence)      # 1.0
print(result.match_method)    # "exact"

# Exact match only (fastest)
config = MappingConfig(enabled_methods=["exact"])
result = map_column("citizen_id", config=config)

# Custom fuzzy threshold
config = MappingConfig(fuzzy_threshold=70)
result = map_column("fist_name", config=config)  # still matches FIRSTNAME

# Batch — map all columns of a DataFrame
import pandas as pd
df = pd.read_csv("your_data.csv")
mappings = map_dataframe(df)
for m in mappings:
    print(f"{m.original_name} → {m.canonical_name} ({m.match_method}, {m.confidence:.2f})")
```

## Configuration

### Method Selection

Control which matching methods run and in what order:

```python
from column_mapper import MappingConfig

# Only exact match
config = MappingConfig(enabled_methods=["exact"])

# Exact + fuzzy (no embedding, fast)
config = MappingConfig(enabled_methods=["exact", "fuzzy"])

# Full pipeline with LLM fallback
config = MappingConfig(
    enabled_methods=["exact", "fuzzy", "embedding", "llm"],
    llm_provider="gemini",
    gemini_api_key="your-key",
)
```

### Load from `.env`

```bash
cp .env.example .env
# Edit .env with your settings
```

```python
from column_mapper import load_config_from_env, map_column

config = load_config_from_env()  # reads .env automatically
result = map_column("เลขบัตรประชาชน", config=config)

# Override specific values
config = load_config_from_env(fuzzy_threshold=70)
```

### LLM Providers

```python
# Ollama (local)
config = MappingConfig(
    enabled_methods=["exact", "fuzzy", "llm"],
    llm_provider="ollama",
    ollama_host="http://localhost:11434",
)

# Gemini API
config = MappingConfig(
    enabled_methods=["exact", "fuzzy", "llm"],
    llm_provider="gemini",
    gemini_api_key="your-gemini-key",
)

# Claude API
config = MappingConfig(
    enabled_methods=["exact", "fuzzy", "llm"],
    llm_provider="claude",
    claude_api_key="your-anthropic-key",
)
```

### Environment Variables

| Variable                        | Description                   | Default                  |
| ------------------------------- | ----------------------------- | ------------------------ |
| `COLUMN_MAPPER_ENABLED_METHODS` | Comma-separated methods       | `exact,fuzzy,embedding`  |
| `COLUMN_MAPPER_FUZZY_THRESHOLD` | Fuzzy score threshold (0-100) | `85`                     |
| `COLUMN_MAPPER_LLM_PROVIDER`    | LLM backend                   | `ollama`                 |
| `COLUMN_MAPPER_LLM_MODEL`       | Model name                    | provider default         |
| `COLUMN_MAPPER_OLLAMA_HOST`     | Ollama URL                    | `http://localhost:11434` |
| `GEMINI_API_KEY`                | Google Gemini API key         | —                        |
| `ANTHROPIC_API_KEY`             | Anthropic Claude API key      | —                        |

## Pipeline Flow

```mermaid
flowchart TD
    A["Input: col_name + sample_values"] --> B["Normalize (always)"]
    B --> C{"enabled_methods loop"}

    C -->|"exact"| D["Exact Match<br/>O(1) alias lookup"]
    D -->|"found"| R["✅ Return ColumnMapping<br/>confidence=1.0"]
    D -->|"not found"| C

    C -->|"fuzzy"| E["Fuzzy Match<br/>rapidfuzz WRatio"]
    E -->|"score ≥ threshold"| R
    E -->|"below threshold"| C

    C -->|"embedding"| F["Embedding Match<br/>cosine similarity"]
    F -->|"≥ high_threshold"| R
    F -->|"≥ low_threshold"| G["Save as candidate"]
    G --> C
    F -->|"below low"| C

    C -->|"llm"| H{"LLM Provider"}
    H -->|"ollama"| I["OllamaProvider<br/>local REST API"]
    H -->|"gemini"| J["GeminiProvider<br/>google-genai SDK"]
    H -->|"claude"| K["ClaudeProvider<br/>anthropic SDK"]
    I & J & K --> L["Parse LLM response"]
    L -->|"valid match"| R
    L -->|"no match"| C

    C -->|"all methods tried"| M{"Embedding<br/>candidate?"}
    M -->|"yes"| R
    M -->|"no"| N["❌ Unknown<br/>→ review_queue.jsonl"]

    style R fill:#2d6a4f,color:#fff
    style N fill:#9d0208,color:#fff
```

> **Note:** The pipeline runs methods in the order specified by `enabled_methods`.
> It stops at the **first confident match**. Normalize is always applied first.

## Project Structure

```
bdi-column-mapping/
├── column_mapper/
│   ├── __init__.py          # Public API exports
│   ├── models.py            # ColumnMapping dataclass
│   ├── config.py            # MappingConfig + load_config_from_env
│   ├── registry.yaml        # Canonical columns + aliases
│   ├── registry.py          # Load & index registry
│   ├── mapper.py            # Main orchestrator
│   ├── steps/
│   │   ├── normalize.py
│   │   ├── exact_match.py
│   │   ├── fuzzy_match.py
│   │   ├── embedding_match.py
│   │   └── llm_match.py
│   └── llm/
│       ├── base.py           # BaseLLMProvider + prompt builder
│       ├── factory.py        # get_llm_provider()
│       ├── ollama_provider.py
│       ├── gemini_provider.py
│       └── claude_provider.py
├── examples/
│   ├── basic_usage.py
│   └── llm_usage.py
├── tests/
├── .env.example
├── pyproject.toml
└── README.md
```
