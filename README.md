# underwriting-tools 🛡️

MCP tool server exposing insurance **underwriting risk-data** and **compliance-screening**
capabilities (geocoding, company lookup, peril exposure, FX, sanctions/PEP screening,
LEI, adverse media) as typed, cached, observable tools for downstream agents.
**Project #1** of the roadmap · read-only · runs on `shared-infra`.

Design: [docs/architecture.md](docs/architecture.md) (HLD) · [docs/lld.md](docs/lld.md) (LLD) ·
[docs/adr/](docs/adr/) · security: [docs/security-policy.md](docs/security-policy.md).

## Requirements
- Python ≥ 3.12 · [uv](https://docs.astral.sh/uv/)

## Install
```bash
uv sync            # creates .venv and installs deps (incl. dev tools)
cp .env.example .env
```

## Run the MCP server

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

## Develop / test
```bash
uv run ruff check .        # lint
uv run mypy src            # type-check (strict)
uv run pytest              # tests (no live network)
```

## shared-infra onboarding

This project **consumes** the shared platform (never spins up its own):

| Capability | Used | How |
|------------|------|-----|
| **Redis** cache | ✅ | `REDIS_URL`; keys prefixed `underwriting:`; **best-effort** (Redis down → cache miss, tools still work) |
| **OTel → Grafana Cloud** | ✅ | `OTEL_SERVICE_NAME`, `OTEL_RESOURCE_ATTRIBUTES=project=underwriting,…`; no-op if `OTEL_EXPORTER_OTLP_ENDPOINT` unset |

**Deliberately NOT used** (recorded decisions):
- **No project Postgres** — the service is stateless (ADR-0004); do **not** run `new-project-db.sh`.
- **No LiteLLM** — there is no LLM in this project.
- **No Vaultwarden secret** — all upstream APIs are free/no-auth (no secrets to store).

## Layout (hexagonal + secure-layered — ADR-0007 / ADR-0009)
```
src/underwriting_tools/
  mcp_server/      transport · middleware · tool registry
  security/        authN/authZ · validation · output filter · rate limit · audit
  application/     use-cases + port interfaces
  domain/          entities + result models (value objects, no I/O)
  infrastructure/  adapters: external APIs · Redis · yente · OTel
  observability/   audit · metrics · tracing
  tools/           thin tool modules (Epic 2)
```

> No API keys: all upstream APIs are free/no-auth. Screening (yente/OpenSanctions) is
> opt-in and **OFF by default** (`SCREENING_ENABLED`, ADR-0002).

### Weather exposure indicator

`get_peril_exposure(lat, lon, peril, *, http)` returns a rough weather indicator
for a location. It reports the largest daily precipitation total (flood, mm),
peak 10 m gust (storm, km/h), or peak 2 m temperature (heat, °C) across seven
UTC days ending six days before the lookup. The result includes the inclusive
date range and fetch timestamp. Incomplete daily data yields a typed error.

This is a coarse historical signal. It cannot estimate a site's probability of
flooding, storm damage, or heat-related loss and should not serve as an actuarial
peril model. [Open-Meteo daily variables](https://open-meteo.com/en/docs/historical-weather-api#daily_parameter_definition)

### Local screening engine (Story 1.4)

From this project directory, start the opt-in profile on a Docker host:

```sh
docker compose --profile screening up -d
docker compose --profile screening logs -f yente
```

OpenSearch defaults to the 512 MiB JVM heap used in the successful local smoke test.
Set `SCREENING_HEAP` to tune it for another host. Allow additional Docker memory
for yente, native allocations and filesystem cache. Initial indexing downloads the
OpenSanctions default dataset and can take an hour or more. The named volume
persists between runs. OpenSearch has no published port. yente listens on host
loopback at port 8000 and downloads list updates over its outbound network.
Use a trusted local machine: processes on that machine can query the API.

This profile uses the bundled civic manifest for eligible non-commercial use.
Commercial screening requires an OpenSanctions data licence and the commercial
delivery configuration. [Data licensing](https://www.opensanctions.org/licensing/)
and [yente deployment](https://yente.followthemoney.tech/).

Once indexing finishes, run `./scripts/check-screening.sh` (requires curl and jq).
It checks local health and readiness, reads the default dataset's indexed version
from the catalog, and verifies a scored match for public fixture Q7747. All
matching requests use loopback. Keep the application setting
`SCREENING_ENABLED=false` until the local engine is ready for Story 2.6.

While running, yente checks for a dataset refresh daily at 03:17 UTC.
Use `./scripts/refresh-screening.sh` for an immediate reindex check and rerun
the smoke check to read the indexed version. To stop the profile and retain
the index, run `docker compose --profile screening down`.

### Local adverse-media screening (Story 2.8)

The importer fetches timestamped standard-feed GDELT GKG archives. Both person
and organization lookups run against SQLite on this host. A lookup never sends
a name to GDELT or opens a publisher URL. Keep the injected short-lived cache
inside the same perimeter, or use the existing NullCache adapter.

From the project directory, backfill the default one-calendar-month window
through the last complete UTC day with the project Python environment:

```sh
START=$(.venv/bin/python -c 'from datetime import UTC, datetime; from underwriting_tools.infrastructure.gdelt_index import window; print(window(datetime.now(UTC).date(), 1)[0].date())')
.venv/bin/python -m underwriting_tools.infrastructure.gdelt_ingest "$START" "$(date -u +%F)"
```

The end date is exclusive. A 30-day window reads 2,880 quarter-hour archives.
Rerun the same command after an interruption or daily to keep coverage current.
Use `--archives DIRECTORY` for predownloaded ZIPs and `--db PATH` for an alternate
database (pass the same path to `NewsIndex` when screening). The default is
`var/gdelt.sqlite3`. Each archive commits atomically. Missing or corrupt archives
leave a coverage gap, and a query spanning a gap returns a typed error.

The index retains named, titled web reports with tone below −5 and matches exact
normalized GKG person and organization mentions. Results use the newest
qualifying report per publisher host. The publication timestamp comes from page
metadata when present, otherwise from the GKG document date. A `none` result
means no qualifying indexed mention in the requested window. Coverage excludes
the separate translation feed, articles without titles, and aliases GDELT did
not extract. Article tone concerns the whole article. A reviewer determines
whether it refers to the same entity and whether the reporting is relevant.
[Source and coverage](https://www.gdeltproject.org/data.html)

### Stdio tool permissions

The MCP server identifies the caller by the UID of the local server process.
One stdio process represents one caller. By default it permits the eight
read-only tools in the permissions matrix. Set `UNDERWRITING_ALLOWED_TOOLS`
in the server environment to restrict that set, for example
`UNDERWRITING_ALLOWED_TOOLS=fx_convert,lookup_lei`. An empty value denies all
calls. Discovery still lists registered tools. The independent
`SCREENING_ENABLED` gate applies to sanctions screening.

The middleware validates arguments, limits each process to five active calls
and 60 admissions per rolling minute, and applies a five-second execution
timeout. Arguments are limited to 16 KiB of compact JSON and structured
responses to 1 MiB. Audit records on stderr carry the UID, registered tool,
argument hash, authorization decision, outcome, and duration. Public HTTP
adapters use an HTTPS destination allowlist. Local yente and the GDELT index
retain their dedicated local paths. These application controls apply to MCP
calls; OS-level filesystem restrictions and network isolation belong to the
deployment environment.

### Hardened stdio deployment

From this project directory, create the data directory once and build the opt-in
MCP image. Each MCP client launches its own container and owns its stdin/stdout.

```sh
mkdir -p var
docker compose --profile mcp build mcp
docker compose --profile mcp run --rm --no-deps -T mcp
```

Use the final command as the client's stdio transport command, with the project
directory as its working directory. UID 10001 must be able to read the index and
traverse the data directory. The server has a read-only root and data mount,
a 128 MiB temporary filesystem, one CPU, 512 MiB of memory, a 128-process limit,
all Linux capabilities dropped, and privilege escalation disabled. Public API
requests use the application destination allowlist. The outbound network still
permits Internet access. Rate limits remain per process.

For live local screening, attach yente to the private screening API network by
applying the updated Compose definition. This may recreate an existing yente
container. The OpenSearch index persists in its named volume. The server uses
the fixed internal address `http://yente:8000`; native runs default to loopback.
The MCP service has no published ports or connection to the OpenSearch network.

```sh
docker compose --profile screening up -d
./scripts/check-screening.sh
.venv/bin/python scripts/check-mcp-container.py
```

The container check requires a populated local GDELT index and ready yente.
It opens the index read-only, verifies the filesystem rejects a write-open,
then calls FX and screening through a real stdio client. It enables screening
only for the test process. For other MCP clients, set `SCREENING_ENABLED=true`
in their server-launch environment if screening is required.

The opt-in importer uses the same image and mounts only the data directory
writable. On a Unix host, use the data owner's non-root UID and GID:

```sh
GDELT_UID="$(id -u)" GDELT_GID="$(id -g)" docker compose --profile ingest run --rm -T gdelt-importer 2026-11-09 2026-12-09
```
