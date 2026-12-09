"""Run the MCP server over standard input and output."""

from underwriting_tools.mcp_server.server import build_server
from underwriting_tools.observability.telemetry import setup_telemetry


def main() -> None:
    setup_telemetry()
    build_server().run(transport="stdio")


if __name__ == "__main__":
    main()
