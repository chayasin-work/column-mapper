"""Step 1: Text normalization for column names."""

from __future__ import annotations

import re
import unicodedata


def normalize(text: str) -> str:
    """Normalize a column name for matching.

    Applies in order:
        1. Unicode NFKC normalization (critical for Thai characters)
        2. Lowercase
        3. Strip leading/trailing whitespace
        4. Remove underscores, hyphens, dots
        5. Collapse multiple spaces into one

    Args:
        text: Raw column name string.

    Returns:
        Normalized string ready for exact or fuzzy matching.

    Examples:
        >>> normalize("  CITIZEN_ID  ")
        'citizenid'
        >>> normalize("เลขบัตรประชาชน")
        'เลขบัตรประชาชน'
        >>> normalize("First-Name")
        'firstname'
    """
    if not text:
        return ""

    # Unicode NFKC — normalizes Thai combining characters and fullwidth chars
    text = unicodedata.normalize("NFKC", text)

    # Lowercase
    text = text.lower()

    # Strip whitespace
    text = text.strip()

    # Remove separators: underscores, hyphens, dots
    text = text.replace("_", "").replace("-", "").replace(".", "")

    # Collapse multiple whitespace into single space
    text = re.sub(r"\s+", " ", text)

    return text
