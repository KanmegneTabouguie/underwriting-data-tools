# underwriting-tools 🛡️

[![CI](https://github.com/KanmegneTabouguie/underwriting-data-tools/actions/workflows/ci.yml/badge.svg)](https://github.com/KanmegneTabouguie/underwriting-data-tools/actions/workflows/ci.yml)
[![Security](https://github.com/KanmegneTabouguie/underwriting-data-tools/actions/workflows/security.yml/badge.svg)](https://github.com/KanmegneTabouguie/underwriting-data-tools/actions/workflows/security.yml)
[![Supply chain](https://github.com/KanmegneTabouguie/underwriting-data-tools/actions/workflows/supply-chain.yml/badge.svg)](https://github.com/KanmegneTabouguie/underwriting-data-tools/actions/workflows/supply-chain.yml)

MCP tool server exposing insurance **underwriting risk-data** and **compliance-screening**
capabilities (geocoding, company & LEI lookup, peril exposure, FX, sanctions/PEP &
adverse-media screening) as typed, cached, observable tools for downstream agents.
**Project #1** · read-only · runs on `shared-infra`.

## Quick start
```bash
uv sync                      # create .venv + install deps
cp .env.example .env
uv run underwriting-tools    # stdio MCP server (an MCP client manages this process)
```
`stdout` carries MCP messages; logs + audit go to `stderr`. No API keys — all upstream
APIs are free/no-auth. Screening (yente/OpenSanctions) is **opt-in, OFF by default**
(`SCREENING_ENABLED`). Calling tools from a client → [docs/operations/usage.md](docs/operations/usage.md).

## Develop / test
```bash
uv run ruff check .          # lint
uv run mypy src              # type-check (strict)
uv run pytest                # tests (no live network)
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
