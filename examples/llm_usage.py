"""
LLM Usage — BDI Column Mapping with LLM providers

Demonstrates column classification using LLM providers:
  - Ollama (local)
  - Gemini API
  - Claude API

Prerequisites:
  1. Copy .env.example → .env and fill in your API keys
  2. Install the provider you want:
       pip install -e ".[ollama]"   # for Ollama (httpx)
       pip install -e ".[gemini]"   # for Gemini (google-genai)
       pip install -e ".[claude]"   # for Claude (anthropic)

Usage:
    cd bdi-column-mapping
    .venv/Scripts/python examples/llm_usage.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from column_mapper import map_column, MappingConfig, load_config_from_env


def separator(title: str):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")


# ════════════════════════════════════════════════════════════════════
#  1. LLM with .env config (auto-detects provider from .env)
# ════════════════════════════════════════════════════════════════════
def demo_llm_from_env():
    separator("1. LLM from .env config")

    # Load config from .env — ensure COLUMN_MAPPER_ENABLED_METHODS includes "llm"
    config = load_config_from_env(
        enabled_methods=["exact", "fuzzy", "llm"],
    )

    print(f"  Provider: {config.llm_provider}")
    print(f"  Model:    {config.llm_model or '(provider default)'}")

    # Test with ambiguous columns that exact/fuzzy might miss
    test_cols = [
        ("water_consumption", ["15.2", "22.8", "10.5"], "water usage column"),
        ("id_number", ["1234567890123"], "could be CID"),
        ("date_of_birth", ["1990-01-15"], "birth date"),
        ("ที่อยู่ปัจจุบัน", [], "current address in Thai"),
    ]

    for col, samples, desc in test_cols:
        r = map_column(col, sample_values=samples, config=config)
        status = "✅" if r.canonical_name else "❌"
        print(f"  {status}  {col:25s} → {r.canonical_name or 'UNKNOWN':20s}  "
              f"(conf={r.confidence:.2f}, method={r.match_method})")
        if r.match_detail:
            print(f"       detail: {r.match_detail}")


# ════════════════════════════════════════════════════════════════════
#  2. Explicit provider config (no .env needed)
# ════════════════════════════════════════════════════════════════════
def demo_explicit_ollama():
    separator("2. Explicit Ollama config (local)")

    config = MappingConfig(
        enabled_methods=["exact", "fuzzy", "llm"],
        llm_provider="ollama",
        llm_model="llama3.2",
        ollama_host="http://localhost:11434",
    )

    r = map_column(
        "consumption_amount",
        sample_values=["150.50", "220.00", "180.75"],
        config=config,
    )
    status = "✅" if r.canonical_name else "❌"
    print(f"  {status}  consumption_amount → {r.canonical_name or 'UNKNOWN'}  "
          f"(conf={r.confidence:.2f}, method={r.match_method})")


def demo_explicit_gemini():
    separator("3. Explicit Gemini config")

    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        print("  ⚠ GEMINI_API_KEY not set — skipping")
        return

    config = MappingConfig(
        enabled_methods=["exact", "fuzzy", "llm"],
        llm_provider="gemini",
        gemini_api_key=api_key,
    )

    r = map_column(
        "รหัสประจำตัว",
        sample_values=["1234567890123"],
        config=config,
    )
    status = "✅" if r.canonical_name else "❌"
    print(f"  {status}  รหัสประจำตัว → {r.canonical_name or 'UNKNOWN'}  "
          f"(conf={r.confidence:.2f}, method={r.match_method})")


def demo_explicit_claude():
    separator("4. Explicit Claude config")

    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        print("  ⚠ ANTHROPIC_API_KEY not set — skipping")
        return

    config = MappingConfig(
        enabled_methods=["exact", "fuzzy", "llm"],
        llm_provider="claude",
        claude_api_key=api_key,
    )

    r = map_column(
        "household_number",
        sample_values=["H-001", "H-002", "H-003"],
        config=config,
    )
    status = "✅" if r.canonical_name else "❌"
    print(f"  {status}  household_number → {r.canonical_name or 'UNKNOWN'}  "
          f"(conf={r.confidence:.2f}, method={r.match_method})")


# ════════════════════════════════════════════════════════════════════
#  MAIN
# ════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║  BDI Column Mapping — LLM Usage Examples                   ║")
    print("╚══════════════════════════════════════════════════════════════╝")

    demo_llm_from_env()
    demo_explicit_ollama()
    demo_explicit_gemini()
    demo_explicit_claude()

    separator("DONE ✅")
    print("  LLM examples completed.\n")
