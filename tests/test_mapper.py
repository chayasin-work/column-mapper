"""Tests for the main mapper orchestrator."""

import pandas as pd

from column_mapper.mapper import map_column, map_dataframe
from column_mapper.config import MappingConfig


# Use config with only exact+fuzzy for fast unit tests
_FAST_CONFIG = MappingConfig(enabled_methods=["exact", "fuzzy"])


class TestMapColumn:
    def test_exact_match_thai(self):
        result = map_column("เลขบัตรประชาชน", config=_FAST_CONFIG)
        assert result.canonical_name == "CID"
        assert result.match_method == "exact"
        assert result.confidence == 1.0

    def test_exact_match_english(self):
        result = map_column("citizen_id", config=_FAST_CONFIG)
        assert result.canonical_name == "CID"
        assert result.match_method == "exact"

    def test_fuzzy_match_typo(self):
        """A typo NOT in the registry should still resolve via fuzzy match."""
        result = map_column("เลขบัตประชาชน", config=_FAST_CONFIG)
        assert result.canonical_name == "CID"
        assert result.match_method == "fuzzy"
        assert result.confidence >= 0.85

    def test_unknown_column(self):
        result = map_column("xyz_totally_unknown", config=_FAST_CONFIG)
        assert result.canonical_name is None
        assert result.match_method == "unknown"
        assert result.confidence == 0.0

    def test_province_thai(self):
        result = map_column("จังหวัด", config=_FAST_CONFIG)
        assert result.canonical_name == "ADDR_PROVINCE"

    def test_case_insensitive(self):
        result = map_column("CITIZEN_ID", config=_FAST_CONFIG)
        assert result.canonical_name == "CID"

    def test_preserves_original_name(self):
        result = map_column("  CITIZEN_ID  ", config=_FAST_CONFIG)
        assert result.original_name == "  CITIZEN_ID  "


class TestMapDataframe:
    def test_maps_all_columns(self):
        df = pd.DataFrame({
            "เลขบัตรประชาชน": ["1234567890123"],
            "ชื่อ": ["สมชาย"],
            "นามสกุล": ["ใจดี"],
            "จังหวัด": ["กรุงเทพมหานคร"],
        })
        results = map_dataframe(df, config=_FAST_CONFIG)
        assert len(results) == 4

        by_name = {r.original_name: r for r in results}
        assert by_name["เลขบัตรประชาชน"].canonical_name == "CID"
        assert by_name["จังหวัด"].canonical_name == "ADDR_PROVINCE"

    def test_empty_dataframe(self):
        df = pd.DataFrame()
        results = map_dataframe(df, config=_FAST_CONFIG)
        assert results == []


class TestEnabledMethods:
    """Test the enabled_methods configuration."""

    def test_exact_only_skips_fuzzy(self):
        """With only exact enabled, typos should NOT match."""
        config = MappingConfig(enabled_methods=["exact"])
        result = map_column("fist_name", config=config)
        assert result.canonical_name is None
        assert result.match_method == "unknown"

    def test_exact_only_still_matches_exact(self):
        """Exact aliases should still work."""
        config = MappingConfig(enabled_methods=["exact"])
        result = map_column("citizen_id", config=config)
        assert result.canonical_name == "CID"
        assert result.match_method == "exact"

    def test_fuzzy_only_also_works(self):
        """Pipeline should work with fuzzy only."""
        config = MappingConfig(enabled_methods=["fuzzy"])
        # "citizen_id" is in the alias index, fuzzy will find it
        result = map_column("citizen_id", config=config)
        assert result.canonical_name == "CID"
        # Could be exact-like score via fuzzy
        assert result.confidence >= 0.85

    def test_empty_enabled_methods_returns_unknown(self):
        """No methods → everything is unknown."""
        config = MappingConfig(enabled_methods=[])
        result = map_column("เลขบัตรประชาชน", config=config)
        assert result.canonical_name is None
        assert result.match_method == "unknown"

    def test_invalid_method_raises(self):
        """Invalid method names should raise ValueError."""
        import pytest
        with pytest.raises(ValueError, match="Invalid methods"):
            MappingConfig(enabled_methods=["exact", "invalid_method"])

    def test_custom_fuzzy_threshold(self):
        """User can adjust fuzzy threshold."""
        # Very strict — typo won't match
        strict = MappingConfig(enabled_methods=["exact", "fuzzy"], fuzzy_threshold=99)
        result = map_column("fist_name", config=strict)
        assert result.canonical_name is None

        # Relaxed — typo will match
        relaxed = MappingConfig(enabled_methods=["exact", "fuzzy"], fuzzy_threshold=60)
        result = map_column("fist_name", config=relaxed)
        assert result.canonical_name is not None
