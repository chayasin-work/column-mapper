"""Tests for text normalization."""

from column_mapper.steps.normalize import normalize


class TestNormalize:
    """Test the normalize function."""

    def test_lowercase(self):
        assert normalize("CITIZEN_ID") == "citizenid"

    def test_strip_whitespace(self):
        assert normalize("  citizen_id  ") == "citizenid"

    def test_remove_underscores(self):
        assert normalize("first_name") == "firstname"

    def test_remove_hyphens(self):
        assert normalize("First-Name") == "firstname"

    def test_remove_dots(self):
        assert normalize("first.name") == "firstname"

    def test_thai_nfkc(self):
        """Thai text should be NFKC-normalized."""
        result = normalize("เลขบัตรประชาชน")
        assert result == "เลขบัตรประชาชน"

    def test_thai_preserves_text(self):
        result = normalize("บัตรประชาชน")
        assert result == "บัตรประชาชน"

    def test_mixed_thai_english(self):
        result = normalize("CID_เลขบัตร")
        assert result == "cidเลขบัตร"

    def test_empty_string(self):
        assert normalize("") == ""

    def test_collapse_whitespace(self):
        assert normalize("first   name") == "first name"

    def test_special_chars_preserved(self):
        """Chars other than _, -, . are preserved."""
        result = normalize("col@name")
        assert result == "col@name"
