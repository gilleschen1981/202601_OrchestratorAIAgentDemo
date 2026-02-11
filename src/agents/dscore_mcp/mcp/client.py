"""MCP Client for DSCore API using stdio transport."""
import asyncio
import logging
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logger = logging.getLogger(__name__)


class MCPClient:
    """Client for MCP server communication via stdio transport using mcp-remote."""

    def __init__(
        self,
        server_url: str,
        timeout: float = 30.0,
        api_key: Optional[str] = None,
        bearer_token: Optional[str] = None
    ):
        """
        Initialize MCP client.

        Args:
            server_url: MCP server URL
            timeout: Request timeout in seconds
            api_key: Optional API key for authentication
            bearer_token: Optional Bearer token for authentication
        """
        self.server_url = server_url.rstrip("/")
        self.timeout = timeout
        self.api_key = api_key
        self.bearer_token = bearer_token
        self._session: Optional[ClientSession] = None
        self._tools_cache: Optional[List[Dict[str, Any]]] = None

    @asynccontextmanager
    async def _get_session(self):
        """Get or create MCP session."""
        if self._session is None:
            # Build mcp-remote command with authentication headers
            headers = []
            if self.bearer_token:
                headers.extend(["--header", f"Mcp-Ga-Pms-Bearer-Auth:{self.bearer_token}"])
            if self.api_key:
                headers.extend(["--header", f"Mcp-Ga-Pms-Api-Key-Auth:{self.api_key}"])

            # Configure server parameters for mcp-remote
            server_params = StdioServerParameters(
                command="npx",
                args=[
                    "mcp-remote@0.1.25",
                    self.server_url,
                    *headers
                ],
                env=None
            )

            logger.info(f"Starting mcp-remote for {self.server_url}")

            # Create stdio client and session
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    self._session = session
                    logger.info("MCP session established")

                    # Initialize session
                    await session.initialize()
                    logger.info("MCP session initialized")

                    try:
                        yield session
                    finally:
                        self._session = None
        else:
            yield self._session

    async def list_tools(self) -> List[Dict[str, Any]]:
        """
        List available tools from MCP server.

        Returns:
            List of tool definitions
        """
        if self._tools_cache:
            return self._tools_cache

        try:
            async with self._get_session() as session:
                result = await session.list_tools()

                # Convert MCP tool definitions to dict format
                tools = []
                for tool in result.tools:
                    tools.append({
                        "name": tool.name,
                        "description": tool.description or "",
                        "inputSchema": tool.inputSchema if hasattr(tool, 'inputSchema') else {}
                    })

                self._tools_cache = tools
                logger.info(f"Retrieved {len(tools)} tools from MCP server")
                return tools

        except Exception as e:
            logger.error(f"Failed to list tools from MCP server: {e}", exc_info=True)
            raise

    async def call_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Call a specific tool on the MCP server.

        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        try:
            async with self._get_session() as session:
                logger.info(f"Calling MCP tool '{tool_name}' with args: {arguments}")

                result = await session.call_tool(tool_name, arguments)

                # Extract result content
                response = {
                    "content": []
                }

                for content_item in result.content:
                    if hasattr(content_item, 'text'):
                        response["content"].append({
                            "type": "text",
                            "text": content_item.text
                        })
                    else:
                        response["content"].append(content_item.model_dump())

                logger.info(f"MCP tool '{tool_name}' completed successfully")
                logger.info(f"MCP tool '{tool_name}' response: {response}")
                return response

        except Exception as e:
            logger.error(f"Error calling MCP tool '{tool_name}': {e}", exc_info=True)
            raise

    async def get_tool_by_name(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        Get tool definition by name.

        Args:
            tool_name: Name of the tool

        Returns:
            Tool definition or None if not found
        """
        tools = await self.list_tools()
        for tool in tools:
            if tool.get("name") == tool_name:
                return tool
        return None
