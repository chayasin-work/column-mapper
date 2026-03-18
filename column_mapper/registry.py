"""Load and index the canonical column registry."""

from __future__ import annotations

import unicodedata
from pathlib import Path

import yaml


_DEFAULT_REGISTRY_PATH = Path(__file__).parent / "registry.yaml"


def load_registry(path: str | Path | None = None) -> dict:
    """Load registry.yaml and return the parsed dict.

    Args:
        path: Path to registry YAML file. Defaults to the bundled registry.yaml.

    Returns:
        Dict keyed by canonical name, each value containing description,
        aliases, sensitive flag, etc.
    """
    path = Path(path) if path else _DEFAULT_REGISTRY_PATH
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _normalize_key(text: str) -> str:
    """Normalize a string for use as an alias index key.

    Applies: NFKC unicode normalization, lowercase, strip whitespace,
    remove underscores and hyphens.
    """
    text = unicodedata.normalize("NFKC", text)
    text = text.lower().strip()
    text = text.replace("_", "").replace("-", "")
    return text


def build_alias_index(registry: dict) -> dict[str, str]:
    """Build a flat lookup dict mapping every normalized alias to its canonical name.

    Args:
        registry: Parsed registry dict from load_registry().

    Returns:
        Dict like {"บัตรประชาชน": "CID", "citizenid": "CID", ...}
        Keys are normalized (lowercase, no separators, NFKC).
    """
    index: dict[str, str] = {}
    for canonical, entry in registry.items():
        # Index the canonical name itself
        index[_normalize_key(canonical)] = canonical
        # Index all aliases
        for alias in entry.get("aliases", []):
            index[_normalize_key(alias)] = canonical
    return index
