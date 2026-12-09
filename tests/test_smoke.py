"""Package and stdio entry point smoke tests."""

import asyncio
import sys

from mcp import Client, StdioServerParameters

import underwriting_tools


def test_package_has_version() -> None:
    assert underwriting_tools.__version__ == "0.1.0"


def test_stdio_entry_point():
    async def run():
        params = StdioServerParameters(command=sys.executable, args=["-m", "underwriting_tools"])
        async with Client(params) as client:
            tools = await client.list_tools()
            assert len(tools.tools) == 8
            result = await client.call_tool(
                "fx_convert",
                {"amount": 12, "from_ccy": "EUR", "to_ccy": "EUR", "date": "2024-01-02"},
            )
            assert not result.is_error and result.structured_content["amount_converted"] == 12

    asyncio.run(run())
