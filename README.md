# underwriting-tools 🛡️

[![CI](https://github.com/KanmegneTabouguie/underwriting-data-tools/actions/workflows/ci.yml/badge.svg)](https://github.com/KanmegneTabouguie/underwriting-data-tools/actions/workflows/ci.yml)
[![Security](https://github.com/KanmegneTabouguie/underwriting-data-tools/actions/workflows/security.yml/badge.svg)](https://github.com/KanmegneTabouguie/underwriting-data-tools/actions/workflows/security.yml)
[![Supply chain](https://github.com/KanmegneTabouguie/underwriting-data-tools/actions/workflows/supply-chain.yml/badge.svg)](https://github.com/KanmegneTabouguie/underwriting-data-tools/actions/workflows/supply-chain.yml)

MCP tool server exposing insurance **underwriting risk-data** and **compliance-screening**
capabilities (geocoding, company & LEI lookup, peril exposure, FX, sanctions/PEP &
adverse-media screening) as typed, cached, observable tools for downstream agents.
**Project #1** · read-only · runs on `shared-infra`.

## System design

![underwriting-tools system design](docs/architecture.png)

Modular monolith, structured **hexagonally**: the domain and use-cases are pure and depend only on
**ports**; every I/O (HTTP, cache, telemetry) is an **adapter**. Full view:
[docs/architecture.md](docs/architecture.md). Regenerate the diagram:
`uv run --with diagrams python docs/architecture_diagram.py` (needs graphviz `dot`).

## Proof (real runs)

Real tool calls against live public sources — typed, minimized results carrying their provenance
(source + timestamp):

![Real tool calls: BAN geocode + Frankfurter FX, typed and sourced](blog/public/proof/tool-output.png)

The token question, **measured** (`tiktoken o200k_base`) — a real gain when the raw payload is large
(geocode −70%, sanctions −52%), but honest about when it is not (`fx_convert` grows: the value there
is reliability + provenance, not token savings):

![Measured token comparison](blog/public/proof/tokens-table.png)

Built like real software — 106 tests passing:

![Test suite passing](blog/public/proof/tests-terminal.png)

## Quick start (clone, verify, run)

**Prerequisites:** Python 3.12+ and [uv](https://docs.astral.sh/uv/getting-started/installation/).
No API keys (all upstream APIs are free / no-auth).

```bash
git clone https://github.com/KanmegneTabouguie/underwriting-data-tools.git
cd underwriting-data-tools
uv sync                      # create .venv + install deps
```

**1. Verify in ~10s (offline, deterministic):**
```bash
uv run pytest                # golden-fixture contract tests → "106 passed"
```

**2. See the 8 tools respond** (offline: starts the server, lists its tools, calls one).
The `EUR→EUR` identity conversion is validated locally, so this needs no network:
```bash
uv run python - <<'PY'
import asyncio, sys
from mcp import Client, StdioServerParameters

async def main():
    srv = StdioServerParameters(command=sys.executable, args=["-m", "underwriting_tools"])
    async with Client(srv) as c:
        print([t.name for t in (await c.list_tools()).tools])
        r = await c.call_tool("fx_convert", {"amount": 100, "from_ccy": "EUR", "to_ccy": "EUR"})
        print(r.structured_content)

asyncio.run(main())
PY
```
Expected: the 8 tool names, then a typed result like
`{'amount_converted': 100.0, 'rate': 1.0, 'from_ccy': 'EUR', 'to_ccy': 'EUR', ..., 'source': 'Frankfurter', 'fetched_at': ...}`.
(Other currency pairs, e.g. `EUR→USD`, call the live Frankfurter API.)

**3. Run it as an MCP server** (stdio; an MCP client normally starts this process):
```bash
uv run underwriting-tools    # waits silently for a client on stdin — this is normal
```
`stdout` carries MCP messages; logs + audit go to `stderr`. Screening (yente/OpenSanctions)
is opt-in, OFF by default (`SCREENING_ENABLED`). Optional GUI to poke tools by hand:
`npx @modelcontextprotocol/inspector uv run underwriting-tools`. Full client guide →
[docs/operations/usage.md](docs/operations/usage.md).

> Tests are **offline by design** (recorded fixtures, no live network) so CI stays
> deterministic. Live/online API testing is planned as a separate, opt-in suite.

## Connect an MCP client (use it, not just test it)

This repo is the **server** half of MCP. You do **not** write a client: an existing host
app (Claude Desktop, Cursor, Cline, an agent) spawns this process and talks JSON-RPC over
stdio. Point it at the launch command below.

**MCP Inspector** (GUI, zero config, click the tools by hand):
```bash
npx @modelcontextprotocol/inspector uv run underwriting-tools
```

**Claude Desktop** (and other config-file clients) — add to its MCP config, then restart:
```json
{
  "mcpServers": {
    "underwriting-tools": {
      "command": "uv",
      "args": ["run", "--directory", "/absolute/path/to/underwriting-data-tools", "underwriting-tools"]
    }
  }
}
```
On macOS the file is `~/Library/Application Support/Claude/claude_desktop_config.json`. The
host launches the command, discovers the 8 tools, and calls them for you. To load local
settings, add `"--env-file", ".env"` before `underwriting-tools` in `args`.

## Develop
```bash
uv run ruff check .          # lint
uv run mypy src              # type-check (strict)
```

## Evaluation
The quality gate is **deterministic golden-fixture contract tests** — no LLM, no live
network. Each tool is checked against a recorded real upstream response in `tests/fixtures/`
and asserted for schema + known-value accuracy (a known address → expected INSEE code; a
known SIREN / LEI → expected entity; a fixed-date FX rate; a listed entity → a scored hit;
a known public holiday). Run `uv run pytest`; CI + security + supply-chain gate every push.

## Layout (hexagonal + secure-layered)
```
src/underwriting_tools/
  mcp_server/      transport · middleware · tool registry
  security/        authN/authZ · validation · output filter · rate limit · audit
  application/     use-cases + port interfaces
  domain/          entities + result models (value objects, no I/O)
  infrastructure/  adapters: external APIs · Redis · yente · OTel
  observability/   audit · metrics · tracing
  tools/           thin tool modules
```

## Docs
- **Design** — [architecture](docs/architecture.md) (HLD) · [lld](docs/lld.md) (LLD) · [ADRs](docs/adr/)
- **Security** — [security-policy](docs/security-policy.md) · [threat-model](docs/threat-model.md) · [permissions-matrix](docs/permissions-matrix.md) · [data-classification](docs/data-classification.md)
- **Operations** — [usage](docs/operations/usage.md) · [screening engine](docs/operations/screening.md) · [adverse-media index](docs/operations/adverse-media.md) · [deployment & runtime security](docs/operations/deployment.md) · [tool reference](docs/operations/tools-reference.md)
- **Config** — consumes shared-infra **Redis** + **OTel** via env ([.env.example](.env.example)); stateless (no Postgres / LiteLLM / secrets — rationale in [docs/adr/](docs/adr/)).
- **Learning** — [docs/learning](docs/learning/index.md)
