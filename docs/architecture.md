# Solution Architecture — 🛡️ Underwriting Data Tool Server

|                         |                                                           |
| ----------------------- | --------------------------------------------------------- |
| **Project**       | #1 (Level 0 — Foundations)                               |
| **Document**      | Solution Architecture Document (SAD) · High-Level Design |
| **Status**        | Draft → PO gate pending                                  |
| **Version**       | 0.2                                                       |
| **Date**          | 2026-12-06                                                |
| **Author / role** | BMAD Architect                                            |
| **Builds on**     | [project-brief.md](project-brief.md) · [prd.md](prd.md)    |
| **Decisions**     | [adr/](adr/) (code-verified ADRs)                          |

**Change log** — *0.2* restructured into a Solution Architecture Document (context,
principles, quality attributes, views, cross-cutting concerns, RAID); integrated the
screening subsystem and GLEIF/GDELT contracts into the body. *0.1* initial HLD.

---

## 1. Executive summary

The Underwriting Data Tool Server is the **reusable MCP tool layer** of the insurance
platform: one service exposing external **risk-data** and **compliance-screening**
capabilities as typed, cached, observable tools that downstream agents (#2, #7, #9,
#18) consume instead of integrating raw APIs. It is **read-only**, runs on the shared
platform, keeps client PII **in-perimeter**, and treats screening results as
**human-adjudicated alerts, never automated decisions**. Nine tools ship over MCP/stdio;
the sanctions/PEP screening engine is **feature-gated (opt-in)**.

## 2. Context & drivers

### 2.1 Business context

Later insurance agents all need the same risk-data capabilities — *where is the risk?
is the counterparty a real, non-sanctioned legal entity? what is the peril exposure?*
Re-integrating raw REST APIs in every agent causes duplication, inconsistent error
handling, and no shared caching or observability. This project owns that enrichment
once, as the **Risk Data** bounded context, upstream of Underwriting.

### 2.2 Goals & non-goals

- **Goals:** a discoverable, typed, resilient, observable set of read-only tools;
  in-perimeter sanctions/PEP/adverse-media screening; provenance on every result.
- **Non-goals (#1):** no writes/actions, no agent/LLM logic (that is #2), no UI, no
  auth-gated APIs, no durable persistence, no portfolio/ongoing monitoring (that is #18).

### 2.3 Stakeholders / consumers

Primary: #2 Quote assistant. Also: #7 Claims-triage, #9 Company due-diligence,
#18 Compliance MAS.

## 3. Architecture principles & constraints

1. **Consume the platform, don't rebuild it** — all capability (cache, telemetry,
   screening engine, later auth/ingress) comes from **shared-infra**.
2. **In-perimeter by default** — client PII never leaves the host (self-host screening).
3. **Read-only** — no side-effecting tools in #1 (ADR-0006).
4. **Alerts, not decisions** — screening flags for human adjudication; SoD enforced (ADR-0003).
5. **Correctness + frugality over scale** — external APIs are the bottleneck → cache-first.
6. **Provenance everywhere** — every result carries `source` + `fetched_at`.
7. **Decisions are code-verified** — every ADR has a QA check.

- **Constraints:** single 16 GB Apple-Silicon host; Docker Compose (no Kubernetes);
  free/no-auth external APIs; OpenSanctions commercial-use needs a licence.

### 3.1 Software design approach

**Architecture style: modular monolith, structured hexagonally (ports & adapters)** —
justified in [ADR-0007](adr/0007-architecture-style.md). One deployable; the
**domain/use-case core is pure** and depends only on **ports**; all I/O is an **adapter**.

| Hexagon                              | Elements                                                                  |
| ------------------------------------ | ------------------------------------------------------------------------- |
| **Core** (domain / use-cases)  | per-tool `validate → orchestrate → map to typed result` (no I/O deps) |
| **Ports**                      | `HttpPort` · `CachePort` · `ScreeningPort` · `TelemetryPort`   |
| **Driving adapter** (inbound)  | MCP/stdio server (later HTTP) → invokes use-cases                        |
| **Driven adapters** (outbound) | httpx per API · Redis cache · yente screening · OTel telemetry         |

**Why:** swapping stdio→HTTP, an API, the cache, or hosted↔self-host screening is a new
adapter with the **core untouched** (Open/Closed + Dependency Inversion). Microservices
would be overkill for one small service; the port boundaries are the future service seams.

**Clean code:** SOLID (one module per tool = SRP; add a tool = add an adapter = OCP;
domain → ports = DIP; small ports = ISP), DRY (shared http client), KISS/YAGNI (stateless,
no DB until needed). **Patterns (fit-for-purpose):** Adapter (I/O), Strategy (per-tool
fetch + fallback), Decorator (http client wraps timeout/retry/breaker/cache/telemetry),
Factory (tool registry → MCP), Circuit-breaker (resilience).

## 4. Requirements

### 4.1 Functional (see PRD FR1–FR9)

Nine tools over an MCP server: `geocode_address` (BAN), `lookup_company`
(Recherche d'entreprises), `get_peril_exposure` (Open-Meteo), `fx_convert`
(Frankfurter), `list_public_holidays` (Nager.Date, optional), `screen_entity`
(yente/OpenSanctions), `lookup_lei` (GLEIF), `screen_adverse_media` (GDELT).

### 4.2 Quality attributes (NFRs) — scenario → mechanism

| Attribute                      | Target scenario                     | Mechanism                                                                                     |
| ------------------------------ | ----------------------------------- | --------------------------------------------------------------------------------------------- |
| **Resilience**           | an upstream API is down mid-call    | per-upstream timeout + retry/backoff + circuit-breaker → typed error; other tools unaffected |
| **Graceful degradation** | Redis is down                       | cache is best-effort → tool still returns (cache miss)                                       |
| **Performance**          | repeated identical lookup           | Redis cache → no external call; p95 dominated by upstream latency                            |
| **Security**             | hostile/malformed upstream payload  | strict Pydantic output validation (injection seed for #2)                                     |
| **Privacy / compliance** | processing a client address or name | PII minimization, short TTL, in-perimeter screening, audit (RGPD, AI-Act)                     |
| **Observability**        | diagnosing a slow tool              | one OTel span/call (`tool`,`upstream`,`latency`,`cache_hit`), filter by `project`   |
| **Cost**                 | high call volume                    | $0 tokens (no LLM); cache + RAM-gated screening                                               |
| **Maintainability**      | adding a new tool                   | typed I/O, respx tests, golden fixtures, CI gate, ADRs                                        |

## 5. Solution overview (HLD)

> This SAD follows the 7-step HLD method
> ([ref](https://www.geeksforgeeks.org/system-design/what-is-high-level-design-learn-system-design/)),
> mapped to this document: requirements/capacity → §4/§5.3, components → §6.2,
> data flow → §6.3, storage → §6.4, scalability/reliability → §7.5, security/deploy/
> monitoring → §7/§8, trade-offs → §9. The **Low-Level Design** (class/sequence/state
> UML, class & interface specs, data structures, patterns, error handling) is
> [**lld.md**](lld.md); implementation detail lives in the [stories](stories/) + code.

### 5.1 Architecture views

**Context & component block** — major components, responsibilities & data flow:

![HLD component diagram](diagrams/hld-components.png)

**Request-flow** — primary request path (solid) vs async / secondary (dashed):

![Request flow](diagrams/request-flow.png)

**Detailed / branded system design** (mingrammer `diagrams`, brand logos):

![Underwriting Data Tool Server — system design](diagrams/architecture.png)

> Diagram-as-code. Branded source: [`diagrams/architecture.py`](diagrams/architecture.py)
> (regenerate: `cd diagrams && . .venv/bin/activate && python3 architecture.py`).
> GFG-style sources: `diagrams/*.dot` (`dot -Tpng <file>.dot -o <file>.png`).
> Convention: **solid = request path · dashed = dependency / telemetry**; verbs on edges.

**Flow in words:** downstream agents call the **FastMCP** server over **stdio**; the
server invokes a **domain tool**, which fetches through the **shared httpx client**
(timeout · retry · breaker) — hitting the **free external APIs** on a cache miss, or
the in-perimeter **yente/OpenSearch** engine for `screen_entity`. The client uses the
**Redis** cache; the server emits **OTLP spans** → **OTel Collector** → **Grafana Cloud**.

### 5.2 Process method

The 12-step system-design process we apply per project (BMAD Architect):

![System design process](diagrams/design-process.png)

### 5.3 Capacity estimation

Lab scale: low QPS (a few calls per agent turn), **single instance**. The **external
APIs are the bottleneck** (rate limits) → cache-first. Storage is small: Redis cache +
(when enabled) an OpenSearch index of OpenSanctions (~hundreds of MB).

## 6. Detailed design

### 6.1 Technology stack

| Concern             | Choice                                                         | Why                                                |
| ------------------- | -------------------------------------------------------------- | -------------------------------------------------- |
| Language / runtime  | **Python 3.12**                                          | roadmap default                                    |
| Packaging / env     | **uv** + `pyproject.toml`                              | fast, reproducible                                 |
| MCP server          | **MCP Python SDK** (`mcp`, `FastMCP`)                | decorator tool registration + JSON schema          |
| Transport           | **stdio** (first)                                        | simplest for #2; HTTP via Traefik later (ADR-0001) |
| HTTP client         | **httpx** (async)                                        | timeouts, async, test-friendly                     |
| Models / validation | **Pydantic v2**                                          | typed tool I/O = JSON schema for free              |
| Cache               | **Redis** (shared-infra)                                 | avoid repeat external calls, respect rate limits   |
| Screening           | **yente + OpenSearch** (OpenSanctions)                   | in-perimeter entity matching (§6.6)               |
| Tests               | **pytest** + **respx**                             | mock httpx; no live calls in CI                    |
| Observability       | **OpenTelemetry SDK** → OTel Collector → Grafana Cloud | one span per tool call                             |
| Lint / types        | **ruff** + **mypy**                                | SWE craft gate                                     |

### 6.2 Components & responsibilities

MCP server (discovery + dispatch) · tool handlers (risk-data + compliance) · shared
httpx client (outbound + resilience) · Redis cache (dedupe) · yente + OpenSearch
(in-perimeter matching) · telemetry (OTel → Grafana Cloud).

### 6.3 Communication & data flow

Agent ↔ server = **MCP over stdio** (sync); server → upstreams = **HTTPS via httpx**
(sync); server → screening = local HTTP to **yente**; server ↔ **Redis**; server →
telemetry = **OTLP** (async). No message queue in #1 — the `SanctionListUpdated` event
arrives in #18 via **NATS**.

### 6.4 Data & storage strategy

Stateless service, **no relational DB** (ADR-0004). Redis = ephemeral cache, key
`underwriting:*`, short TTL (PII). OpenSearch = OpenSanctions index owned by yente,
daily refresh. **No durable PII storage** (RGPD).

### 6.5 Tool contracts

Each tool = a Pydantic input + output model; FastMCP derives the JSON schema. **Every
result carries `source` + `fetched_at`** (provenance/traceability, PRD §4).

| Tool                     | Input                                                    | Output (key fields)                                                                                                                                                 |
| ------------------------ | -------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `geocode_address`      | `query, postcode?`                                     | `label, lat, lon, insee, score, source="BAN", fetched_at`                                                                                                         |
| `screen_entity`        | `name, entity_type, birth_date?, country?, threshold?` | `decision (clear \| review), hits[{ caption, schema, match_score, topics, datasets, matched_fields }], screened_at, dataset_version, source="OpenSanctions/yente"` |
| `lookup_lei`           | `q`                                                    | `lei, legal_name, legal_address, status, registration_status, parent_lei?, ultimate_parent_lei?, source="GLEIF", fetched_at`                                      |
| `screen_adverse_media` | `name, months?`                                        | `signal (none \| review), articles[{ title, url, published, tone, domain }], source="GDELT", fetched_at`                                                           |

Adverse media = **signal/alert only** (tone threshold + domain dedupe; log a name hash,
not the raw name). GLEIF adds corporate-hierarchy fields for beneficial-ownership context.

### 6.6 Screening subsystem (yente + OpenSanctions)

**Engine:** self-hosted **yente** (OpenSanctions matching API, FollowTheMoney model)
over an **OpenSearch** index. **In-perimeter** — client names never leave the host.

![Screening data flow](diagrams/screening-flow.png)

- `review` hits are **alerts for human adjudication** — the tool never auto-decides (ADR-0003).
- Every screen writes an **audit** record; hits are **explainable** (list + matched fields).
- **RAM-gated:** OpenSearch is the heaviest piece → **opt-in `screening` profile** (ADR-0002).

### 6.7 Integration & resilience

- Per-upstream **timeout** (e.g. 5 s) + **retry** (2×, exponential backoff) on 5xx/timeout.
- Upstream 4xx / empty / malformed → **typed tool error** (no stack leak) so the caller
  can decide (retry / abstain / ask the user).
- **Circuit-breaker** per upstream (skip for N seconds after repeated failures) to
  protect latency and rate limits.

## 7. Cross-cutting concerns

### 7.1 Security (MCP — OWASP MCP Top 10 · Zero-Trust)

**Principle:** the agent may *propose* a tool call; deterministic software decides if it
is authorized, safe and executable. **Deny-by-default, fail-closed** (ADR-0008). Every
call runs a **centralized security pipeline** (authenticate → authorize tool → validate
args → resource authz → business policy → approval → execute → filter output → audit) —
see [security-policy.md](security-policy.md) §1, implemented as middleware (ADR-0009).

Applied in #1: **narrow business tools** only (no SQL/shell/arbitrary-URL); **strict
input validation** (Pydantic `extra="forbid"` + bounds); **output filtering/minimization**;
**egress allowlist** (only the known APIs + local yente); **audit** of every call (PII
hashed); **non-root / read-only FS / resource limits**; **supply-chain CI** (pin, SCA,
SAST, secret-scan, SBOM). No secrets (free APIs). Upstream content is **data, not
instructions** (prompt-injection seed; full handling #23).

**Deferred (justified, mandatory later):** OAuth/Authentik authN+authZ and tenant
isolation when exposed over **HTTP / multi-tenant** (#21/#24); human **approval + SoD**
for mutating tools (#18/#20); paid-budget **denial-of-wallet** caps when paid APIs/LLM
appear (#22). Full posture: [threat-model.md](threat-model.md) ·
[permissions-matrix.md](permissions-matrix.md) · [data-classification.md](data-classification.md).

### 7.2 Privacy & compliance

PII minimized (addresses/names) — short TTL, no durable storage, log hashes not raw
values (RGPD). Screening/adverse-media: sensitive data, in-perimeter, audited,
human-adjudicated (**LCB-FT/AML**; the **AI Act applies downstream**, to the agents that
consume these results — #1 has no AI). OpenSanctions **commercial licence** caveat tracked.

### 7.3 Observability

One OTel span per tool call (`tool`, `upstream`, `latency_ms`, `cache_hit`, `status`);
filter in Grafana by `project=underwriting`.

**Signal → storage wiring:** three signals (**traces, metrics, logs**) go over **OTLP**
to the local collector, which makes **one** OTLP export to **Grafana Cloud**, whose
gateway **demuxes by signal** to managed backends (not self-hosted on a 16 GB Mac):

![Observability — signal → storage wiring](diagrams/observability.png)

- **Isolation:** `OTEL_SERVICE_NAME=underwriting-tools` + `OTEL_RESOURCE_ATTRIBUTES=project=underwriting,deployment.environment=local`.
- **LLM telemetry is a separate path:** LiteLLM → **Langfuse Cloud**. #1 has no LLM → OTel triad only; #2+ also get Langfuse.
- **Self-host later:** swap the single exporter for per-signal exporters (`otlp`→Tempo, `prometheusremotewrite`→Mimir, `loki`→Loki); the three-pipeline structure already supports it.

### 7.4 Cost / FinOps

$0 tokens (no LLM). Cost discipline = **cache** external calls (Redis) + **RAM-gated**
screening (OpenSearch only when the profile is up).

### 7.5 Scalability & reliability

One instance suffices now. If needed later: expose MCP over **HTTP behind Traefik** —
the service is stateless → horizontal scale is trivial (shared Redis; yente/OpenSearch
scale independently). Screening is opt-in and **non-blocking** for other tools.

## 8. Deployment & operations

**shared-infra onboarding** (consume, don't spin up):

| Capability                             | Used?                           | Note                                                                         |
| -------------------------------------- | ------------------------------- | ---------------------------------------------------------------------------- |
| **Redis**                        | ✅                              | key prefix `underwriting:`; short TTL (PII)                                |
| **OTel → Grafana Cloud**        | ✅                              | `OTEL_SERVICE_NAME` + `project=underwriting` resource attrs              |
| **yente + OpenSearch**           | ✅ opt-in `screening` profile | RAM-gated; recommend in shared-infra compose (reusable by #18 + finance KYC) |
| **Postgres (new-project-db.sh)** | ❌                              | stateless — no persistence                                                  |
| **LiteLLM**                      | ❌                              | no LLM in this project                                                       |
| **Traefik / Authentik**          | ⏳                              | only when MCP is exposed over HTTP (ADR-0001)                                |
| **Vaultwarden**                  | ❌                              | no secrets (free APIs)                                                       |

Deployment: Docker Compose on shared-infra; stdio locally; `screening` profile opt-in.

## 9. Architecture decisions (ADRs) & scope gating

Trade-offs are formalized as **code-verified ADRs** — the QA step of each story confirms
the code matches the ADR (e.g. the gate really returns its documented error). See
[adr/](adr/):

- **[0001](adr/0001-mcp-transport-stdio.md)** stdio transport first ·
  **[0002](adr/0002-in-perimeter-screening-gated.md)** in-perimeter screening **gated OFF by default** (`SCREENING_ENABLED`) ·
  **[0003](adr/0003-screening-alerts-human-adjudicated.md)** screening = **alerts, human-adjudicated (SoD)** ·
  **[0004](adr/0004-stateless-redis-only.md)** stateless + Redis only ·
  **[0005](adr/0005-screening-cache-dataset-version.md)** cache by `dataset_version` ·
  **[0006](adr/0006-read-only-scope.md)** read-only scope.

**Shipped vs gated vs parked** (reversible):

![Scope & feature gates](diagrams/scope-gates.png)

## 10. Quality assurance / test strategy

- **Unit:** mock httpx with **respx**; assert parsing, validation, error mapping, cache.
- **Golden fixtures:** recorded real responses in `tests/fixtures/`; contract tests
  assert schema + known-value accuracy (INSEE code, coords within tolerance, SIREN).
- **MCP discovery test:** the server lists all tools with valid schemas.
- **Security regression tests** (`tests/security/`, `tests/adversarial/`): negative
  validation, injection/SSRF, prompt-injection, output-leak, deny-by-default/fail-closed,
  limits — the security **definition of done** (story 3.5, [security-policy.md](security-policy.md) §4).
- **No live network in CI** — fixtures only. CI green (incl. security gate) = the project's eval gate (stories 3.3 + 3.5).

## 11. Risks, assumptions, dependencies (RAID)

| Type       | Item                                                                                        | Response                                             |
| ---------- | ------------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| Risk       | External APIs throttle / are unavailable                                                    | cache-first + breaker; typed errors; no hard SLA     |
| Risk       | OpenSanctions **commercial licence** for production                                   | tracked; self-host/non-commercial for the lab        |
| Risk       | OpenSearch RAM on 16 GB host                                                                | opt-in `screening` profile (ADR-0002)              |
| Risk       | Adverse-media noise / false positives                                                       | tone threshold + dedupe; signal-only, human-reviewed |
| Risk       | Geocoding/company lookup are **France-only**                                          | documented scope; non-FR out of scope                |
| Assumption | shared-infra (Redis, OTel, later yente) is available                                        | per platform convention                              |
| Assumption | Free APIs stay free/available at lab scale                                                  | revisit if tiers change                              |
| Dependency | shared-infra · external free APIs · MCP SDK                                               | —                                                   |
| Open issue | holidays tool in v1? · HTTP transport timing? · yente in shared-infra vs project compose? | §12                                                 |

## 12. Open decisions

- Include FR5 holidays in v1, or defer? *(default: build — trivial)*
- stdio only for v1, HTTP later? *(default: stdio only — ADR-0001)*
- yente + OpenSearch in shared-infra compose (recommended, reusable) vs this project's compose?

## 13. References & appendices

- [project-brief.md](project-brief.md) · [prd.md](prd.md) · [stories/](stories/) · [adr/](adr/)
- Platform: shared-infra · Roadmap: `../../../ROADMAP.md`
- Ubiquitous language & domain events: project brief.

### Appendix A — repository structure

```Shell
projects/01-underwriting-data-tools/
├── pyproject.toml              # uv project + deps (pinned)
├── uv.lock                     # locked dependencies
├── .env.example                # REDIS_URL, OTEL_*  (no API keys)
├── README.md
├── docs/                       # BMAD + security docs
│   ├── project-brief.md  prd.md  architecture.md
│   ├── threat-model.md         # STRIDE + OWASP MCP Top 10
│   ├── permissions-matrix.md   # tool → risk → scope → approval
│   ├── data-classification.md  # PII / sensitive handling
│   ├── security-policy.md      # pipeline + controls + test DoD
│   ├── stories/  adr/  diagrams/
├── src/underwriting_tools/
│   ├── mcp_server/             # transport, middleware, registry
│   ├── security/               # authN · authZ · validation · output filter
│   │                           #   rate limiter · policies · audit · secrets
│   ├── application/            # use-cases + port interfaces
│   ├── domain/                 # entities + business rules (no I/O)
│   ├── infrastructure/         # external-API adapters · cache · yente
│   ├── observability/          # audit · metrics · tracing
│   └── tools/                  # thin: geocode · company · peril · fx
│                               #   holidays · screen · lei · adverse_media
├── tests/
│   ├── unit/  integration/
│   ├── security/               # negative + injection + SSRF + limits
│   ├── adversarial/            # prompt-injection / malicious content
│   └── fixtures/               # recorded golden responses (JSON)
├── deploy/                     # docker / (kubernetes later) / terraform
└── .github/workflows/          # ci.yml · security.yml
```
