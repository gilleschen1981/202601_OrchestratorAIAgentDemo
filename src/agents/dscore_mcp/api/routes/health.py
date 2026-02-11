"""Health check endpoint."""
from fastapi import APIRouter, Depends
from agents.dscore_mcp.mcp import MCPClient
from agents.dscore_mcp.api.dependencies import get_mcp_client
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
async def health_check(
    mcp_client: MCPClient = Depends(get_mcp_client)
) -> Dict[str, Any]:
    """
    Health check endpoint.

    Returns:
        Health status
    """
    try:
        # Try to list tools to verify MCP connection
        tools = await mcp_client.list_tools()
        return {
            "status": "healthy",
            "mcp_connected": True,
            "mcp_tools_count": len(tools),
            "service": "DSCoreMCP Agent"
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "mcp_connected": False,
            "error": str(e),
            "service": "DSCoreMCP Agent"
        }


@router.get("/tools")
async def list_tools(
    mcp_client: MCPClient = Depends(get_mcp_client)
) -> Dict[str, Any]:
    """
    List available MCP tools.

    Returns:
        List of available tools
    """
    try:
        tools = await mcp_client.list_tools()
        return {
            "tools": tools,
            "count": len(tools)
        }
    except Exception as e:
        logger.error(f"Failed to list tools: {e}")
        return {
            "error": str(e),
            "tools": [],
            "count": 0
        }
