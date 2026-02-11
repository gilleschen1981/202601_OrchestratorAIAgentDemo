"""FastAPI dependency injection."""

from functools import lru_cache
from pathlib import Path

from orchestrator.a2a.client import A2AClient
from orchestrator.config import config
from orchestrator.core.context_manager import ContextManager
from orchestrator.core.intent_engine import IntentEngine
from orchestrator.llm.factory import get_llm_provider
from orchestrator.registry.agent_registry import AgentRegistry
from orchestrator.registry.intent_registry import IntentRegistry


@lru_cache()
def get_config_dir() -> Path:
    """Get the configuration directory path."""
    return Path(__file__).parent.parent.parent.parent / "config"


@lru_cache()
def get_intent_registry() -> IntentRegistry:
    """Get the singleton intent registry."""
    registry = IntentRegistry(config_dir=get_config_dir())
    registry.load()
    return registry


@lru_cache()
def get_agent_registry() -> AgentRegistry:
    """Get the singleton agent registry."""
    registry = AgentRegistry(config_dir=get_config_dir())
    registry.load()
    return registry


@lru_cache()
def get_llm_provider_instance():
    """Get the singleton LLM provider."""
    return get_llm_provider()


@lru_cache()
def get_intent_engine() -> IntentEngine:
    """Get the singleton intent engine."""
    return IntentEngine(
        llm_provider=get_llm_provider_instance(),
        intent_registry=get_intent_registry(),
    )


@lru_cache()
def get_context_manager() -> ContextManager:
    """Get the singleton context manager."""
    return ContextManager()


@lru_cache()
def get_a2a_client() -> A2AClient:
    """Get the singleton A2A client."""
    return A2AClient(timeout=config.a2a_timeout, max_retries=config.a2a_max_retries)
