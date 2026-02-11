"""LLM Provider factory - creates the appropriate provider based on configuration."""

import logging

from orchestrator.config import config
from orchestrator.llm.base import LLMProvider
from orchestrator.llm.gemini import GeminiProvider

logger = logging.getLogger(__name__)


def get_llm_provider(
    region: str = "international",
    provider_type: str | None = None,
    **kwargs,
) -> LLMProvider:
    """Get an LLM provider based on region and configuration.

    Args:
        region: Deployment region ('international' or 'china').
        provider_type: Explicit provider type ('gemini', 'qwen', etc.)
        **kwargs: Additional provider configuration.

    Returns:
        LLMProvider instance.

    Raises:
        ValueError: If provider configuration is invalid.
    """
    # Explicit provider type takes precedence
    if provider_type:
        provider = provider_type.lower()
    elif region == "china":
        provider = "qwen"
    else:
        provider = config.llm_provider

    logger.info(f"Creating LLM provider: {provider} (region: {region})")

    if provider == "gemini":
        return GeminiProvider(
            default_model=kwargs.get("model", config.llm_model),
            project_id=kwargs.get("project_id"),
        )
    elif provider == "qwen":
        # Qwen provider will be implemented in Phase 2
        raise NotImplementedError(
            "Qwen provider not yet implemented. "
            "Please use 'gemini' or set region to 'international'."
        )
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")
