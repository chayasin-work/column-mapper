"""Configuration for the column mapping pipeline."""

from __future__ import annotations

import os
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# Valid method names for the pipeline
VALID_METHODS = {"exact", "fuzzy", "embedding", "llm"}


@dataclass
class MappingConfig:
    """Tuneable parameters for the matching pipeline.

    Attributes:
        enabled_methods: Ordered list of matching methods to run.
            Valid values: "exact", "fuzzy", "embedding", "llm".
            Pipeline runs top-to-bottom, stops at first confident match.
        fuzzy_threshold: Minimum rapidfuzz score (0-100) to accept a fuzzy match.
        embedding_high_threshold: Cosine similarity >= this → confident embedding match.
        embedding_low_threshold: Cosine similarity >= this → candidate (lower confidence).
        embedding_model: HuggingFace model name for sentence-transformers.
        llm_provider: LLM backend — "ollama", "gemini", or "claude".
        llm_model: Model name for the LLM provider (empty = provider default).
        ollama_host: Ollama API base URL.
        gemini_api_key: Google Gemini API key.
        claude_api_key: Anthropic Claude API key.
        sample_size: Number of sample rows to use per column for matching.
        top_k: Number of candidate alternatives to return for audit.
    """

    enabled_methods: list[str] = field(
        default_factory=lambda: ["exact", "fuzzy", "embedding"]
    )

    # Fuzzy match
    fuzzy_threshold: int = 85

    # Embedding match
    embedding_model: str = "paraphrase-multilingual-MiniLM-L12-v2"
    embedding_high_threshold: float = 0.80
    embedding_low_threshold: float = 0.60

    # LLM match
    llm_provider: str = "ollama"
    llm_model: str = ""
    ollama_host: str = "http://localhost:11434"
    gemini_api_key: str = ""
    claude_api_key: str = ""

    # General
    sample_size: int = 10
    top_k: int = 3

    def __post_init__(self):
        """Validate enabled_methods."""
        invalid = set(self.enabled_methods) - VALID_METHODS
        if invalid:
            raise ValueError(
                f"Invalid methods: {invalid}. Valid: {VALID_METHODS}"
            )


# ---------------------------------------------------------------------------
# Factory: load config from environment / .env
# ---------------------------------------------------------------------------

def load_config_from_env(
    dotenv_path: str | None = None,
    **overrides,
) -> MappingConfig:
    """Build MappingConfig from environment variables + keyword overrides.

    Reads a .env file (if python-dotenv is installed), then reads
    env vars with the COLUMN_MAPPER_ prefix.  Keyword arguments in
    ``overrides`` take highest priority.

    Env var mapping:
        COLUMN_MAPPER_ENABLED_METHODS  → comma-separated method list
        COLUMN_MAPPER_FUZZY_THRESHOLD  → int (0-100)
        COLUMN_MAPPER_LLM_PROVIDER     → "ollama" | "gemini" | "claude"
        COLUMN_MAPPER_LLM_MODEL        → model name string
        COLUMN_MAPPER_OLLAMA_HOST      → URL
        COLUMN_MAPPER_EMBEDDING_MODEL  → HuggingFace model name
        GEMINI_API_KEY                 → Gemini API key
        ANTHROPIC_API_KEY              → Claude / Anthropic API key

    Args:
        dotenv_path: Optional path to .env file.  If None, searches
            current working directory for ``.env``.
        **overrides: Keyword arguments forwarded to MappingConfig.

    Returns:
        Configured MappingConfig instance.
    """
    # Attempt to load .env (gracefully skip if python-dotenv not installed)
    try:
        from dotenv import load_dotenv
        load_dotenv(dotenv_path or ".env", override=False)
    except ImportError:
        logger.debug("python-dotenv not installed — skipping .env file")

    kwargs: dict = {}

    # enabled_methods
    methods_str = os.environ.get("COLUMN_MAPPER_ENABLED_METHODS")
    if methods_str:
        kwargs["enabled_methods"] = [
            m.strip() for m in methods_str.split(",") if m.strip()
        ]

    # fuzzy_threshold
    threshold_str = os.environ.get("COLUMN_MAPPER_FUZZY_THRESHOLD")
    if threshold_str:
        kwargs["fuzzy_threshold"] = int(threshold_str)

    # LLM provider & model
    provider = os.environ.get("COLUMN_MAPPER_LLM_PROVIDER")
    if provider:
        kwargs["llm_provider"] = provider

    model = os.environ.get("COLUMN_MAPPER_LLM_MODEL")
    if model:
        kwargs["llm_model"] = model

    # Ollama host
    host = os.environ.get("COLUMN_MAPPER_OLLAMA_HOST")
    if host:
        kwargs["ollama_host"] = host

    # Embedding model
    emb_model = os.environ.get("COLUMN_MAPPER_EMBEDDING_MODEL")
    if emb_model:
        kwargs["embedding_model"] = emb_model

    # API keys (standard env var names)
    gemini_key = os.environ.get("GEMINI_API_KEY")
    if gemini_key:
        kwargs["gemini_api_key"] = gemini_key

    claude_key = os.environ.get("ANTHROPIC_API_KEY")
    if claude_key:
        kwargs["claude_api_key"] = claude_key

    # overrides win
    kwargs.update(overrides)

    return MappingConfig(**kwargs)


# Convenience default
DEFAULT_CONFIG = MappingConfig()
