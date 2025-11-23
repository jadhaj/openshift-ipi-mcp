"""Main entry point for the IPI Provisioner MCP server."""

import os
from fastmcp import FastMCP

from .config import validate_required_config
from .tools.config_tools import register_config_tools
from .tools.bmc_tools import register_bmc_tools
from .tools.network_tools import register_network_tools
from .tools.cluster_tools import register_cluster_tools


def create_server() -> FastMCP:
    """Create and configure the MCP server with all tools."""
    # Validate required configuration before creating server
    validate_required_config()

    # Create FastMCP instance
    mcp = FastMCP("IPI Provisioner MCP Server")

    # Register all tool categories
    register_config_tools(mcp)
    register_bmc_tools(mcp)
    register_network_tools(mcp)
    register_cluster_tools(mcp)

    return mcp


def main():
    """Main entry point for the server."""
    mcp = create_server()

    # Get configuration from environment
    transport = os.environ.get("MCP_TRANSPORT", "stdio")

    if transport == "sse":
        # SSE transport with host configuration
        host = os.environ.get("MCP_HOST", "127.0.0.1")
        port = int(os.environ.get("MCP_PORT", "8000"))
        print(f"Starting IPI Provisioner MCP server with transport '{transport}' on {host}:{port}")
        print(f"SSE endpoint will be available at: http://{host}:{port}/sse")
        mcp.run(
            transport="sse",
            host=host,
            port=port
        )
    elif transport == "http" or transport == "streamable-http":
        # Streamable HTTP transport
        host = os.environ.get("MCP_HOST", "127.0.0.1")
        port = int(os.environ.get("MCP_PORT", "8000"))
        print(f"Starting IPI Provisioner MCP server with transport '{transport}' on {host}:{port}")
        print(f"HTTP endpoint will be available at: http://{host}:{port}/mcp")
        mcp.run(
            transport="http",
            host=host,
            port=port
        )
    elif transport == "stdio":
        # STDIO transport (default) - no additional output needed
        mcp.run(transport="stdio")
    else:
        # Default to stdio for unknown transports
        print(f"Unknown transport '{transport}', defaulting to stdio")
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
