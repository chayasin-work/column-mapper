"""Tests for the canonical column registry."""

from column_mapper.registry import load_registry, build_alias_index


EXPECTED_CANONICALS = [
    "CID", "FIRSTNAME", "LASTNAME", "FULLNAME",
    "ADDR_HOUSE_NO", "ADDR_VILLAGE", "ADDR_ALLEY", "ADDR_LANE", "ADDR_ROAD",
    "ADDR_SUBDISTRICT", "ADDR_SUBDISTRICT_CODE",
    "ADDR_DISTRICT", "ADDR_DISTRICT_CODE",
    "ADDR_PROVINCE", "ADDR_POSTCODE",
    "ORG_NAME", "ORG_CODE", "DATE",
]


class TestLoadRegistry:
    def test_loads_without_error(self):
        registry = load_registry()
        assert isinstance(registry, dict)

    def test_all_canonicals_present(self):
        registry = load_registry()
        for name in EXPECTED_CANONICALS:
            assert name in registry, f"Missing canonical: {name}"

    def test_each_entry_has_aliases(self):
        registry = load_registry()
        for name, entry in registry.items():
            assert "aliases" in entry, f"{name} missing aliases"
            assert len(entry["aliases"]) > 0, f"{name} has empty aliases"

    def test_each_entry_has_description(self):
        registry = load_registry()
        for name, entry in registry.items():
            assert "description" in entry, f"{name} missing description"


class TestBuildAliasIndex:
    def test_builds_index(self):
        registry = load_registry()
        index = build_alias_index(registry)
        assert isinstance(index, dict)
        assert len(index) > 0

    def test_thai_alias_resolves(self):
        registry = load_registry()
        index = build_alias_index(registry)
        assert index.get("บัตรประชาชน") == "CID"

    def test_english_alias_resolves(self):
        registry = load_registry()
        index = build_alias_index(registry)
        assert index.get("citizenid") == "CID"

    def test_canonical_itself_resolves(self):
        registry = load_registry()
        index = build_alias_index(registry)
        assert index.get("cid") == "CID"

    def test_province_thai(self):
        registry = load_registry()
        index = build_alias_index(registry)
        assert index.get("จังหวัด") == "ADDR_PROVINCE"

    def test_province_english(self):
        registry = load_registry()
        index = build_alias_index(registry)
        assert index.get("province") == "ADDR_PROVINCE"
