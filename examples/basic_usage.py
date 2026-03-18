"""
Basic Usage — BDI Column Mapping

Demonstrates:
  1. Single column mapping (default: exact + fuzzy + embedding)
  2. Custom config (exact only, exact+fuzzy only)
  3. Adjustable fuzzy threshold
  4. DataFrame batch mapping
  5. Loading config from .env

Usage:
    cd bdi-column-mapping
    .venv/Scripts/python examples/basic_usage.py
"""

import os
import sys
import time

import pandas as pd

# Ensure the project root is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from column_mapper import (
    map_column,
    map_dataframe,
    MappingConfig,
    load_config_from_env,
)


def separator(title: str):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")


# ════════════════════════════════════════════════════════════════════
#  1. Default config (exact + fuzzy + embedding)
# ════════════════════════════════════════════════════════════════════
def demo_default():
    separator("1. Default config — exact + fuzzy + embedding")

    # Disable embedding for speed in this demo
    config = MappingConfig(enabled_methods=["exact", "fuzzy"])

    test_cols = [
        "เลขบัตรประชาชน",  # exact → CID
        "fist_name",        # fuzzy → FIRSTNAME
        "จังหวัด",          # exact → ADDR_PROVINCE
        "xyz_unknown",      # unknown
    ]

    for col in test_cols:
        r = map_column(col, config=config)
        status = "✅" if r.canonical_name else "❌"
        print(f"  {status}  {col:25s} → {r.canonical_name or 'UNKNOWN':20s}  "
              f"(conf={r.confidence:.2f}, method={r.match_method})")


# ════════════════════════════════════════════════════════════════════
#  2. Exact match only
# ════════════════════════════════════════════════════════════════════
def demo_exact_only():
    separator("2. Exact match only — typos will NOT match")

    config = MappingConfig(enabled_methods=["exact"])

    test_cols = [
        "เลขบัตรประชาชน",  # exact → CID ✅
        "fist_name",        # NOT in registry → unknown ❌
        "citizen_id",       # exact → CID ✅
    ]

    for col in test_cols:
        r = map_column(col, config=config)
        status = "✅" if r.canonical_name else "❌"
        print(f"  {status}  {col:25s} → {r.canonical_name or 'UNKNOWN':20s}  "
              f"(conf={r.confidence:.2f}, method={r.match_method})")


# ════════════════════════════════════════════════════════════════════
#  3. Adjustable fuzzy threshold
# ════════════════════════════════════════════════════════════════════
def demo_fuzzy_threshold():
    separator("3. Fuzzy threshold — strict (95) vs relaxed (70)")

    col = "fist_name"  # typo of "first_name"

    for threshold in [95, 85, 70]:
        config = MappingConfig(
            enabled_methods=["exact", "fuzzy"],
            fuzzy_threshold=threshold,
        )
        r = map_column(col, config=config)
        status = "✅" if r.canonical_name else "❌"
        print(f"  {status}  threshold={threshold:3d}  →  "
              f"{r.canonical_name or 'UNKNOWN':20s}  "
              f"(conf={r.confidence:.2f}, method={r.match_method})")


# ════════════════════════════════════════════════════════════════════
#  4. DataFrame batch mapping
# ════════════════════════════════════════════════════════════════════
def demo_batch():
    separator("4. DataFrame batch mapping")

    sample_dir = os.path.join(os.path.dirname(__file__), "..", "sample_data")
    hh_file = os.path.join(sample_dir, "household_registration.csv")

    if not os.path.exists(hh_file):
        print("  ⚠ sample_data/household_registration.csv not found — skipping")
        return

    config = MappingConfig(enabled_methods=["exact", "fuzzy"])

    t0 = time.perf_counter()
    df = pd.read_csv(hh_file, nrows=100)
    mappings = map_dataframe(df, config=config)
    elapsed = time.perf_counter() - t0

    print(f"  Loaded {len(df)} rows, {len(df.columns)} columns\n")
    print(f"  {'Column':25s} → {'Canonical':20s}  Conf    Method")
    print(f"  {'-'*25}   {'-'*20}  ------  ----------")
    for m in mappings:
        status = "✅" if m.canonical_name else "❌"
        print(f"  {status} {m.original_name:24s} → {m.canonical_name or 'UNKNOWN':20s}  "
              f"{m.confidence:.2f}    {m.match_method}")

    mapped = sum(1 for m in mappings if m.canonical_name)
    print(f"\n  Result: {mapped}/{len(mappings)} columns mapped in {elapsed:.2f}s")


# ════════════════════════════════════════════════════════════════════
#  5. Load config from .env
# ════════════════════════════════════════════════════════════════════
def demo_env_config():
    separator("5. Load config from .env")

    config = load_config_from_env()
    print(f"  enabled_methods : {config.enabled_methods}")
    print(f"  fuzzy_threshold : {config.fuzzy_threshold}")
    print(f"  llm_provider    : {config.llm_provider}")
    print(f"  ollama_host     : {config.ollama_host}")

    r = map_column("เลขบัตรประชาชน", config=config)
    print(f"\n  map_column('เลขบัตรประชาชน') → {r.canonical_name}  "
          f"(conf={r.confidence:.2f}, method={r.match_method})")


# ════════════════════════════════════════════════════════════════════
#  MAIN
# ════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║  BDI Column Mapping — Basic Usage Examples                 ║")
    print("╚══════════════════════════════════════════════════════════════╝")

    demo_default()
    demo_exact_only()
    demo_fuzzy_threshold()
    demo_batch()
    demo_env_config()

    separator("DONE ✅")
    print("  All examples completed.\n")
