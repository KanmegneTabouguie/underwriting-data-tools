# Usage — running the MCP server & calling tools

From this project directory, start the stdio server with `uv run underwriting-tools`.
An MCP client normally starts and manages this process. Set its working directory
to this project so local GDELT lookups can find the index. To load settings from
your local environment file, start it with `uv run --env-file .env underwriting-tools`.
Standard output carries MCP messages. Application diagnostics and audit records go to stderr.

The following client discovers the tools and performs an offline identity conversion:

```bash
.venv/bin/python - <<'PYTHON'
import asyncio
import sys
from mcp import Client, StdioServerParameters

async def main():
    server = StdioServerParameters(command=sys.executable, args=["-m", "underwriting_tools"])
    async with Client(server) as client:
        print([tool.name for tool in (await client.list_tools()).tools])
        result = await client.call_tool(
            "fx_convert", {"amount": 100, "from_ccy": "EUR", "to_ccy": "EUR"}
        )
        print(result.content if result.is_error else result.structured_content)

asyncio.run(main())
PYTHON
```
