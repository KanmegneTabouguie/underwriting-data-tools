# ADR-0007 — Architecture style: modular monolith + hexagonal (ports & adapters)

- **Status:** Accepted · reversible
- **Date:** 2026-12-06

## Context
#1 is one small service on a 16 GB host. It must stay **highly testable** and keep its
I/O **swappable** (transport stdio→HTTP; each external API; cache; hosted↔self-host
screening). Full microservices would add deploy/ops overhead with no benefit at this size.

## Decision
Build a **modular monolith** (one deployable) structured **hexagonally (ports &
adapters)**: a **pure domain/use-case core** that depends only on **ports**; all I/O is
an **adapter** behind a port. Not microservices (premature distribution).

- **Core:** per-tool `validate → orchestrate → map to typed result` (no I/O imports).
- **Ports:** `HttpPort`, `CachePort`, `ScreeningPort`, `TelemetryPort`.
- **Driving adapter:** MCP/stdio server (later HTTP).
- **Driven adapters:** httpx (per API), Redis cache, yente screening, OTel telemetry.

## Consequences
- ＋ Testable (mock ports); swappable adapters (OCP + DIP); a context (e.g. screening)
  can later be extracted into its own service across its port — cheaply.
- − Slightly more indirection than a flat script (acceptable for the payoff).
- Reversible: the port boundaries are exactly the future service seams.

## Verification (QA)
Domain/use-case modules import **no** I/O library directly (only ports); adapters
implement ports; every port is mockable in tests.
