"""Factory for creating LLM provider instances."""

from __future__ import annotations

import logging

from column_mapper.llm.base import BaseLLMProvider

logger = logging.getLogger(__name__)

# Provider name → (module path, class name)
_PROVIDER_REGISTRY: dict[str, tuple[str, str]] = {
    "ollama": ("column_mapper.llm.ollama_provider", "OllamaProvider"),
    "gemini": ("column_mapper.llm.gemini_provider", "GeminiProvider"),
    "claude": ("column_mapper.llm.claude_provider", "ClaudeProvider"),
}


def get_llm_provider(
    provider_name: str,
    *,
    model: str = "",
    ollama_host: str = "http://localhost:11434",
    gemini_api_key: str = "",
    claude_api_key: str = "",
) -> BaseLLMProvider:
    """Create an LLM provider instance by name.

    Args:
        provider_name: One of "ollama", "gemini", "claude".
        model: Model name override (empty = provider default).
        ollama_host: Ollama API base URL.
        gemini_api_key: Gemini API key.
        claude_api_key: Claude / Anthropic API key.

    Returns:
        Configured BaseLLMProvider instance.

    Raises:
        ValueError: If provider_name is unknown.
    """
    provider_name = provider_name.lower().strip()

    if provider_name not in _PROVIDER_REGISTRY:
        raise ValueError(
            f"Unknown LLM provider: '{provider_name}'. "
            f"Valid: {list(_PROVIDER_REGISTRY.keys())}"
        )

    module_path, class_name = _PROVIDER_REGISTRY[provider_name]

    # Lazy import
    import importlib
    module = importlib.import_module(module_path)
    provider_cls = getattr(module, class_name)

    # Build kwargs per provider
    if provider_name == "ollama":
        return provider_cls(model=model, host=ollama_host)
    elif provider_name == "gemini":
        return provider_cls(api_key=gemini_api_key, model=model)
    elif provider_name == "claude":
        return provider_cls(api_key=claude_api_key, model=model)

    # Should never reach here
    raise ValueError(f"Unhandled provider: {provider_name}")
