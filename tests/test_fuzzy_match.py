"""Tests for fuzzy match step."""

from column_mapper.registry import load_registry, build_alias_index
from column_mapper.steps.fuzzy_match import fuzzy_match


def _get_index():
    return build_alias_index(load_registry())


class TestFuzzyMatch:
    def test_thai_typo_cid(self):
        """เลขบัตรประชน (missing า) should fuzzy-match to CID."""
        index = _get_index()
        result = fuzzy_match("เลขบัตรประชน", index, threshold=85)
        assert result is not None
        assert result.canonical_name == "CID"
        assert result.confidence >= 0.85

    def test_english_typo(self):
        """Slight typo in English alias should still match."""
        index = _get_index()
        result = fuzzy_match("citizn_id", index, threshold=70)
        assert result is not None
        assert result.canonical_name == "CID"

    def test_below_threshold_returns_none(self):
        """Completely unrelated string should return None."""
        index = _get_index()
        result = fuzzy_match("xyzabc123", index, threshold=85)
        assert result is None

    def test_has_candidates(self):
        """Result should include candidates list."""
        index = _get_index()
        result = fuzzy_match("เลขบัตรประชน", index, threshold=80, top_k=3)
        assert result is not None
        assert len(result.candidates) > 0
        assert "score" in result.candidates[0]

    def test_match_method_is_fuzzy(self):
        index = _get_index()
        result = fuzzy_match("เลขบัตรประชน", index, threshold=80)
        assert result is not None
        assert result.match_method == "fuzzy"

    def test_empty_input(self):
        index = _get_index()
        result = fuzzy_match("", index, threshold=85)
        assert result is None
