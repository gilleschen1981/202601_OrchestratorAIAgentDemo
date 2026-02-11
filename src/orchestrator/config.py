"""Centralized configuration for the Orchestrator service."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class OrchestratorConfig(BaseSettings):
    """Configuration for Gen AI Orchestrator."""

    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000

    # LLM settings
    llm_provider: str = "gemini"
    llm_model: str = "gemini-2.0-flash"

    # A2A client settings
    a2a_timeout: float = 30.0
    a2a_max_retries: int = 3

    model_config = SettingsConfigDict(
        env_prefix="ORCHESTRATOR_", env_file=".env", extra="ignore"
    )


config = OrchestratorConfig()
