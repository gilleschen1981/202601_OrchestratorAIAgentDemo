"""FastAPI dependencies for DSCoreMCP Agent."""
from agents.dscore_mcp.mcp import MCPClient
from agents.dscore_mcp.llm import ParameterExtractor
from agents.dscore_mcp.config import config


_mcp_client: MCPClient | None = None
_parameter_extractor: ParameterExtractor | None = None


def get_mcp_client() -> MCPClient:
    """Get MCP client instance (singleton)."""
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = MCPClient(
            server_url=config.mcp_server_url,
            timeout=config.mcp_timeout,
            api_key=config.mcp_api_key if config.mcp_api_key else None,
            bearer_token=config.mcp_bearer_token if config.mcp_bearer_token else None
        )
    return _mcp_client


def get_parameter_extractor() -> ParameterExtractor:
    """Get parameter extractor instance (singleton)."""
    global _parameter_extractor
    if _parameter_extractor is None:
        _parameter_extractor = ParameterExtractor(
            model_name=config.llm_model,
            temperature=0.0,
        )
    return _parameter_extractor
