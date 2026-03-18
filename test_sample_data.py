"""
Test script: Run column_mapper against real sample data.

Usage:
    .venv/Scripts/python test_sample_data.py
"""

import os
import sys
import time
import pandas as pd

# ── ensure the project is importable ──────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))

from column_mapper import map_column, map_dataframe, MappingConfig, ColumnMapping

# ── paths ─────────────────────────────────────────────────────────
SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "sample_data")
HH_FILE    = os.path.join(SAMPLE_DIR, "household_registration.csv")
WATER_FILE = os.path.join(SAMPLE_DIR, "water_usage.csv")

# fast config — skip embedding & LLM for speed
FAST_CONFIG = MappingConfig(use_embedding=False, use_llm=False)


def separator(title: str):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")


# ════════════════════════════════════════════════════════════════════
#  1. Single-column mapping tests (per CSV header)
# ════════════════════════════════════════════════════════════════════
def test_single_column_mapping():
    separator("1. Single-column mapping — household_registration.csv")

    hh_cols = [
        "cid", "prefix", "first_name", "last_name", "birth_date",
        "gender", "address_no", "moo", "tambon", "amphoe",
        "province", "postal_code", "registration_date", "household_id",
    ]

    results: list[ColumnMapping] = []
    for col in hh_cols:
        r = map_column(col, config=FAST_CONFIG)
        results.append(r)
        status = "✅" if r.canonical_name else "❌"
        print(f"  {status}  {col:25s} → {r.canonical_name or 'UNKNOWN':20s}  "
              f"(conf={r.confidence:.2f}, method={r.match_method})")

    separator("1. Single-column mapping — water_usage.csv")

    water_cols = [
        "record_id", "household_id", "meter_id", "cid",
        "billing_month", "meter_reading_start", "meter_reading_end",
        "usage_m3", "unit_price_thb", "total_amount_thb",
        "payment_status", "payment_date", "province",
    ]

    for col in water_cols:
        r = map_column(col, config=FAST_CONFIG)
        results.append(r)
        status = "✅" if r.canonical_name else "❌"
        print(f"  {status}  {col:25s} → {r.canonical_name or 'UNKNOWN':20s}  "
              f"(conf={r.confidence:.2f}, method={r.match_method})")

    # summary
    mapped   = sum(1 for r in results if r.canonical_name)
    unmapped = len(results) - mapped
    print(f"\n  Summary: {mapped}/{len(results)} mapped, {unmapped} unknown")

    return results


# ════════════════════════════════════════════════════════════════════
#  2. Thai-alias mapping tests (simulate Thai column headers)
# ════════════════════════════════════════════════════════════════════
def test_thai_alias_mapping():
    separator("2. Thai-alias mapping — simulated Thai headers")

    thai_headers = {
        "เลขบัตรประชาชน":    "CID",
        "ชื่อ":              "FIRSTNAME",
        "นามสกุล":           "LASTNAME",
        "วันเกิด":           "DATE",
        "เพศ":               "GENDER",
        "จังหวัด":           "ADDR_PROVINCE",
        "รหัสไปรษณีย์":      "ADDR_POSTCODE",
        "ตำบล":              "ADDR_TAMBON",
        "อำเภอ":             "ADDR_AMPHOE",
        "บ้านเลขที่":        "ADDR_HOUSE_NO",
        "หมู่":              "ADDR_MOO",
        "คำนำหน้า":          "PREFIX",
    }

    passed = 0
    for thai, expected in thai_headers.items():
        r = map_column(thai, config=FAST_CONFIG)
        ok = r.canonical_name == expected
        if ok:
            passed += 1
        status = "✅" if ok else "❌"
        print(f"  {status}  {thai:25s} → {r.canonical_name or 'UNKNOWN':20s}  "
              f"(expected={expected}, conf={r.confidence:.2f}, method={r.match_method})")

    print(f"\n  Thai alias accuracy: {passed}/{len(thai_headers)}")


# ════════════════════════════════════════════════════════════════════
#  3. Typo / fuzzy match tests
# ════════════════════════════════════════════════════════════════════
def test_fuzzy_matching():
    separator("3. Fuzzy matching — typos & variations")

    typos = {
        "fist_name":        "FIRSTNAME",
        "lst_name":         "LASTNAME",
        "provine":          "ADDR_PROVINCE",
        "post_code":        "ADDR_POSTCODE",
        "จังหวด":           "ADDR_PROVINCE",     # missing ั
        "เลขบตรประชาชน":    "CID",               # missing ั
        "ชื่อจริง":          "FIRSTNAME",
    }

    passed = 0
    for typo, expected in typos.items():
        r = map_column(typo, config=FAST_CONFIG)
        ok = r.canonical_name == expected
        if ok:
            passed += 1
        status = "✅" if ok else "❌"
        print(f"  {status}  {typo:25s} → {r.canonical_name or 'UNKNOWN':20s}  "
              f"(expected={expected}, conf={r.confidence:.2f}, method={r.match_method})")

    print(f"\n  Fuzzy match accuracy: {passed}/{len(typos)}")


# ════════════════════════════════════════════════════════════════════
#  4. DataFrame batch mapping — household_registration.csv
# ════════════════════════════════════════════════════════════════════
def test_batch_household():
    separator("4. Batch mapping — household_registration.csv")

    t0 = time.perf_counter()
    df = pd.read_csv(HH_FILE, nrows=100)  # first 100 rows for speed
    print(f"  Loaded {len(df)} rows, {len(df.columns)} columns")
    print(f"  Columns: {list(df.columns)}")

    mappings = map_dataframe(df, config=FAST_CONFIG)
    elapsed = time.perf_counter() - t0

    print(f"\n  {'Column':25s} → {'Canonical':20s}  Conf    Method")
    print(f"  {'-'*25}   {'-'*20}  ------  ----------")
    for m in mappings:
        status = "✅" if m.canonical_name else "❌"
        print(f"  {status} {m.original_name:24s} → {m.canonical_name or 'UNKNOWN':20s}  "
              f"{m.confidence:.2f}    {m.match_method}")

    mapped = sum(1 for m in mappings if m.canonical_name)
    print(f"\n  Result: {mapped}/{len(mappings)} columns mapped in {elapsed:.2f}s")

    return mappings


# ════════════════════════════════════════════════════════════════════
#  5. DataFrame batch mapping — water_usage.csv
# ════════════════════════════════════════════════════════════════════
def test_batch_water():
    separator("5. Batch mapping — water_usage.csv")

    t0 = time.perf_counter()
    df = pd.read_csv(WATER_FILE, nrows=100)
    print(f"  Loaded {len(df)} rows, {len(df.columns)} columns")
    print(f"  Columns: {list(df.columns)}")

    mappings = map_dataframe(df, config=FAST_CONFIG)
    elapsed = time.perf_counter() - t0

    print(f"\n  {'Column':25s} → {'Canonical':20s}  Conf    Method")
    print(f"  {'-'*25}   {'-'*20}  ------  ----------")
    for m in mappings:
        status = "✅" if m.canonical_name else "❌"
        print(f"  {status} {m.original_name:24s} → {m.canonical_name or 'UNKNOWN':20s}  "
              f"{m.confidence:.2f}    {m.match_method}")

    mapped = sum(1 for m in mappings if m.canonical_name)
    print(f"\n  Result: {mapped}/{len(mappings)} columns mapped in {elapsed:.2f}s")

    return mappings


# ════════════════════════════════════════════════════════════════════
#  6. Data sample — show mapped columns with sample values
# ════════════════════════════════════════════════════════════════════
def test_data_sample():
    separator("6. Data sample — mapped columns with values")

    df = pd.read_csv(HH_FILE, nrows=5)
    mappings = map_dataframe(df, config=FAST_CONFIG)

    col_map = {m.original_name: m.canonical_name for m in mappings if m.canonical_name}
    print(f"\n  Column rename map:")
    for orig, canon in col_map.items():
        print(f"    {orig:25s} → {canon}")

    # rename and show
    df_renamed = df.rename(columns=col_map)
    print(f"\n  Preview (first 5 rows, renamed columns):")
    print(df_renamed.to_string(index=False))


# ════════════════════════════════════════════════════════════════════
#  MAIN
# ════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║  BDI Column Mapping — Sample Data Test                     ║")
    print("╚══════════════════════════════════════════════════════════════╝")

    test_single_column_mapping()
    test_thai_alias_mapping()
    test_fuzzy_matching()
    test_batch_household()
    test_batch_water()
    test_data_sample()

    separator("DONE ✅")
    print("  All sample data tests completed.\n")
