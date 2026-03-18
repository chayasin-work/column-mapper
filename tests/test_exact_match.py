"""Tests for exact match step."""

from column_mapper.registry import load_registry, build_alias_index
from column_mapper.steps.exact_match import exact_match


def _get_index():
    return build_alias_index(load_registry())


class TestExactMatch:
    def test_thai_alias_cid(self):
        index = _get_index()
        result = exact_match("บัตรประชาชน", index)
        assert result is not None
        assert result.canonical_name == "CID"
        assert result.confidence == 1.0
        assert result.match_method == "exact"

    def test_english_alias_cid(self):
        index = _get_index()
        result = exact_match("citizenid", index)
        assert result is not None
        assert result.canonical_name == "CID"

    def test_firstname_thai(self):
        index = _get_index()
        result = exact_match("ชื่อ", index)
        assert result is not None
        assert result.canonical_name == "FIRSTNAME"

    def test_province_english(self):
        index = _get_index()
        result = exact_match("province", index)
        assert result is not None
        assert result.canonical_name == "ADDR_PROVINCE"

    def test_unknown_returns_none(self):
        index = _get_index()
        result = exact_match("xyz_random_column", index)
        assert result is None

    def test_postcode_thai(self):
        index = _get_index()
        result = exact_match("รหัสไปรษณีย์", index)
        assert result is not None
        assert result.canonical_name == "ADDR_POSTCODE"
