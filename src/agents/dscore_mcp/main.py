"""DSCoreMCP Agent - FastAPI entry point."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from agents.base import create_agent_app
from agents.dscore_mcp.api.routes import a2a, health
from agents.dscore_mcp.config import config
from agents.dscore_mcp.mcp import MCPClient

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup: verify MCP connection
    mcp_client = MCPClient(
        server_url=config.mcp_server_url,
        timeout=config.mcp_timeout,
        api_key=config.mcp_api_key if config.mcp_api_key else None,
        bearer_token=config.mcp_bearer_token if config.mcp_bearer_token else None
    )
    try:
        tools = await mcp_client.list_tools()
        logger.info(f"✓ Connected to MCP server at {config.mcp_server_url}")
        logger.info(f"✓ Found {len(tools)} available tools")
        for tool in tools:
            logger.info(f"  - {tool.get('name', 'unknown')}")
    except Exception as e:
        logger.error(f"✗ Failed to connect to MCP server: {e}")
        logger.warning("Agent will start but MCP calls may fail")

    yield

    # Shutdown
    logger.info("Shutting down DSCoreMCP Agent")


# Create FastAPI app
app = create_agent_app(
    title="DSCoreMCP Agent",
    description="Agent for DSCore core business operations via MCP protocol",
    version="1.0.0"
)

# Set lifespan
app.router.lifespan_context = lifespan

# Include routes
app.include_router(a2a.router, tags=["A2A"])
app.include_router(health.router, tags=["Health"])


def main():
    """Run the agent server."""
    import uvicorn
    logger.info(f"Starting DSCoreMCP Agent on {config.mcp_host}:{config.mcp_port}")
    uvicorn.run(
        "agents.dscore_mcp.main:app",
        host=config.mcp_host,
        port=config.mcp_port,
        reload=True
    )


if __name__ == "__main__":
    main()
