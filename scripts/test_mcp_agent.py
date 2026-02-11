#!/usr/bin/env python3
"""Test DSCoreMCP Agent."""
import sys
import asyncio
import logging
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from agents.dscore_mcp.mcp import MCPClient
from agents.dscore_mcp.config import config

# Enable debug logging
logging.basicConfig(level=logging.DEBUG, format='%(levelname)s: %(message)s')


async def test_mcp_connection():
    """Test MCP server connection."""
    print("=" * 60)
    print("Testing DSCoreMCP Agent")
    print("=" * 60)
    print()

    # Create MCP client
    print(f"Connecting to MCP server: {config.server_url}")
    print(f"API Key configured: {'Yes' if config.api_key else 'No'}")
    print(f"Bearer Token configured: {'Yes' if config.bearer_token else 'No'}")
    client = MCPClient(
        server_url=config.server_url,
        timeout=config.timeout,
        api_key=config.api_key if config.api_key else None,
        bearer_token=config.bearer_token if config.bearer_token else None
    )

    try:
        # Test listing tools
        print("\nListing available tools...")
        tools = await client.list_tools()

        print(f"\n✓ Successfully connected to MCP server")
        print(f"✓ Found {len(tools)} available tools:")
        print()

        for i, tool in enumerate(tools, 1):
            name = tool.get("name", "unknown")
            description = tool.get("description", "No description")
            print(f"  {i}. {name}")
            print(f"     {description}")
            print()

        return True

    except Exception as e:
        print(f"\n✗ Failed to connect to MCP server:")
        print(f"  Error: {e}")
        print()
        print("Note: This is expected if the MCP server is not accessible.")
        print("The agent will still start but MCP calls will fail.")
        return False


if __name__ == "__main__":
    result = asyncio.run(test_mcp_connection())
    sys.exit(0 if result else 1)
