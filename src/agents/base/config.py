"""Shared base configuration for all agents."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentBaseConfig(BaseSettings):
    """Base configuration shared by all agents.

    All agents inherit from this class to share common settings
    such as LLM model and Google Cloud configuration.
    """

    # Shared LLM settings
    llm_model: str = "gemini-2.0-flash"
    google_project_id: str = ""
    google_location: str = "us-central1"

    model_config = SettingsConfigDict(
        env_prefix="AGENT_", env_file=".env.agent", extra="ignore"
    )
