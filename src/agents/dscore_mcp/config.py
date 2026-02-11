"""Configuration for DSCoreMCPAgent."""

from agents.base.config import AgentBaseConfig


class DSCoreMCPConfig(AgentBaseConfig):
    """Configuration for DSCoreMCP Agent."""

    # Server settings
    mcp_port: int = 8011
    mcp_host: str = "0.0.0.0"

    # MCP settings
    mcp_server_url: str = "https://app.getgram.ai/mcp/ds-jru-ds_core_api"
    mcp_timeout: float = 30.0
    mcp_api_key: str = ""  # API key for MCP authentication
    mcp_bearer_token: str = ""  # Bearer token for MCP authentication

    # MCP orchestration
    mcp_use_llm_orchestration: bool = False


config = DSCoreMCPConfig()
