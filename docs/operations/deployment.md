# Deployment & runtime security (stdio)

## Stdio tool permissions

The MCP server identifies the caller by the UID of the local server process.
One stdio process represents one caller. By default it permits the eight
read-only tools in the permissions matrix. Set `UNDERWRITING_ALLOWED_TOOLS`
in the server environment to restrict that set, for example
`UNDERWRITING_ALLOWED_TOOLS=fx_convert,lookup_lei`. An empty value denies all
calls. Discovery still lists registered tools. The independent
`SCREENING_ENABLED` gate applies to sanctions screening.

`UNDERWRITING_RESULT_CHANNEL` selects which result representation the server forwards:
`both` (default, maximum host compatibility — sends `structured_content` plus a text
fallback) or `structured`/`text` (a single channel, roughly halving result tokens for
structured-aware hosts).

The middleware validates arguments, limits each process to five active calls
and 60 admissions per rolling minute, and applies a five-second execution
timeout. Arguments are limited to 16 KiB of compact JSON and structured
responses to 1 MiB. Audit records on stderr carry the UID, registered tool,
argument hash, authorization decision, outcome, and duration. Public HTTP
adapters use an HTTPS destination allowlist. Local yente and the GDELT index
retain their dedicated local paths. These application controls apply to MCP
calls; OS-level filesystem restrictions and network isolation belong to the
deployment environment.

## Hardened stdio deployment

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
