# PRD — 🛡️ Underwriting Data Tool Server

- **BMAD role:** PM
- **Project:** #1  ·  **Date:** 2026-12-06  ·  **Status:** draft → PO gate pending
- **Builds on:** [project-brief.md](project-brief.md)

## 1. Goal

Deliver a tested, observable **MCP tool server** exposing underwriting risk-data
capabilities, consumable by downstream insurance agents starting with #2.

## 2. Functional requirements

Each tool: typed Pydantic input/output, input validation, upstream error → typed tool
error, cache-aware, traced.

| ID | Tool | Input | Output (key fields) | Upstream API (free) |
|----|------|-------|---------------------|---------------------|
| FR1 | `geocode_address` | `query: str`, `postcode?: str` | normalized label, lat, lon, INSEE code, score | **BAN** `api-adresse.data.gouv.fr` (no key) |
| FR2 | `lookup_company` | `q: str` *(name or SIREN/SIRET)* | denomination, siren, siret, naf, status, address | **Recherche d'entreprises** `recherche-entreprises.api.gouv.fr` (no key) |
| FR3 | `get_peril_exposure` | `lat: float`, `lon: float`, `peril: enum` | summary stats (e.g. max precip, wind) + window | **Open-Meteo** (no key) |
| FR4 | `fx_convert` | `amount: float`, `from: ccy`, `to: ccy`, `date?` | converted amount, rate, date | **Frankfurter** `api.frankfurter.dev` (no key) |
| FR5 | `list_public_holidays` *(optional)* | `year: int`, `country: iso2` | list of {date, name} | **Nager.Date** (no key) |
| FR6 | **MCP server** | — | tools discoverable w/ JSON schemas over **stdio** | MCP Python SDK |

## 3. Non-functional requirements

- **Typing & validation:** Pydantic v2 models; `mypy` clean.
- **Testing:** `pytest`; HTTP mocked with **respx** (no live calls in CI); **golden
  fixtures** (recorded real responses) for contract tests.
- **CI:** GitHub Actions — `ruff` (lint) + `mypy` + `pytest` must pass.
- **Resilience:** per-upstream timeout, retry w/ backoff, typed errors on failure.
- **Observability:** OTel span per tool call (`tool`, `upstream`, `latency`, `cache_hit`)
  → shared OTel Collector → Grafana Cloud (`service.name=underwriting-tools`,
  `project=underwriting`).
- **Packaging:** `uv` + `pyproject.toml`; runnable as `python -m underwriting_tools`.

## 4. AI-Act risk tier & governance

- **Tier: minimal** — this component contains **no AI**. BUT it **feeds high-risk**
  underwriting (#2+), so two obligations attach *here*:
  - **Provenance & traceability:** every tool result records `source`, `fetched_at`,
    and upstream status — so downstream decisions are auditable.
  - **Data minimization (RGPD):** addresses are personal data → short cache TTL, no
    long-term storage, log only what's needed.
- Transparency / human-oversight / explainability obligations attach to the downstream
  *agent*, not this layer.

## 5. Eval criteria (the gate for "done")

No LLM here → eval is **deterministic contract testing**, not Promptfoo/RAGAS (those
arrive at #2/#14):

- **Golden fixtures:** a small set of known inputs → expected canonical outputs
  (e.g. a known address → expected INSEE code + lat/lon within tolerance; a known SIREN
  → expected denomination).
- **Accuracy asserts:** geocode coordinates within tolerance; company resolution exact
  on SIREN; FX rate matches recorded fixture.
- **Contract asserts:** every tool returns schema-valid output or a typed error.
- **Coverage:** every tool + the MCP discovery path has a test. CI green = gate passed.

## 6. FinOps budget

- **Token cost: $0** — no LLM calls in this project.
- **Cost discipline that still applies:** **cache** geocode/company lookups in Redis
  (avoid repeat external calls + respect rate limits); polite client; short TTL. The
  FinOps lesson here is *caching + external-call frugality*, not token control.

## 7. Epics & stories

### Epic 1 — Scaffold & shared-infra onboarding
- **1.1** Scaffold Python package (`uv`, `pyproject`, `ruff`, `mypy`, `pytest`), repo layout, `.env.example`.
- **1.2** shared-infra onboarding: Redis cache (prefix `underwriting:`), OTel env vars; document that **no project DB** (stateless) and **no LiteLLM** (no LLM) are needed.
- **1.3** CI (GitHub Actions: ruff + mypy + pytest, no live network).
- **1.5** Supply-chain & CI security hardening (pin + `uv.lock`, SCA, SAST, secret-scan, SBOM, provenance).

### Epic 2 — Domain tools (each: Pydantic I/O + mocked tests + golden fixture)
- **2.1** `geocode_address` (BAN)
- **2.2** `lookup_company` (Recherche d'entreprises)
- **2.3** `get_peril_exposure` (Open-Meteo)
- **2.4** `fx_convert` (Frankfurter)
- **2.5** `list_public_holidays` (Nager.Date) *(optional)*

### Epic 3 — MCP server & cross-cutting
- **3.1** Expose all tools via MCP (FastMCP) with JSON schemas over stdio; `__main__` entrypoint.
- **3.2** Shared HTTP client (httpx async) + timeout/retry/backoff + Redis cache + OTel spans + structured logging.
- **3.3** Golden-fixture contract tests + CI gate; README with run instructions.
- **3.4** Security middleware pipeline (deny-by-default, fail-closed; validation, output filter, rate/resource limits, egress allowlist, audit).
- **3.5** Security regression tests (injection/SSRF, prompt-injection, output-leak, limits) — security definition of done.

> **Security:** this project is an MCP server → the **OWASP MCP Top 10 / Zero-Trust**
> baseline applies (deny-by-default, narrow tools, validation, audit, limits, supply-chain).
> See `threat-model.md`, `permissions-matrix.md`, `data-classification.md`, `security-policy.md`.

**Dependency:** Epic 1 → Epic 2 (needs the client/cache from 3.2 pattern — so build a
thin client in 1.x or start 3.2 early) → Epic 3 wiring. Sharded stories in
[stories/](stories/).

---

## Added — FR7 `screen_entity` + screening requirements

### FR7 `screen_entity` (sanctions / PEP / watchlist screening)
- **Input:** `ScreenInput { name: str, entity_type: "person"|"company", birth_date?: date, country?: iso2, threshold?: float }`
- **Output:** `ScreenResult { decision: "clear"|"review", hits: list[Hit], screened_at: datetime, dataset_version: str, source: "OpenSanctions/yente" }` where `Hit { caption, schema, match_score, topics: [sanction|pep|…], datasets: [...], matched_fields }`
- **Upstream:** self-hosted **yente** `/match` (OpenSanctions index in OpenSearch) — **in-perimeter**.

### Added NFR
- yente + OpenSearch stood up as an **opt-in shared-infra `screening` profile** (RAM-gated, like Indra's `ingest`).
- **Audit log** of every screen (input hash, result, `dataset_version`, timestamp) — compliance evidence.
- **Configurable threshold**; each hit returns a match **explanation** (matched fields + list).

### Governance (screening = regulated by LCB-FT/AML; feeds high-risk AI downstream)
- **Human oversight:** `review` hits must be human-adjudicated; the tool **never auto-rejects** (AML; and AI-Act when a downstream agent decides).
- **Traceability:** audit record per screen (AML record-keeping; supports downstream AI-Act logging).
- **RGPD:** sensitive data → in-perimeter, minimized retention; lawful basis asserted by the compliance context.
- **Explainability:** every hit states which list + what matched.

### Eval (added golden fixtures)
- A **known listed entity** (public OFAC/OpenSanctions sample) → expected **hit**, high score, correct list.
- A **clearly-clean name** → **no hit** / below threshold.
- A **near-homonym** → exercises threshold + false-positive behavior.
- Track **recall** (don't miss true hits) and **precision** (false-positive rate) against the golden set.

### FinOps (added)
- No token cost. Cost = **self-host compute + OpenSearch RAM**.
- **Caching caveat:** a screen result is only valid for a given `dataset_version` → cache keyed by `(entity_hash, dataset_version)`, short TTL, **invalidated on list refresh**. Never serve a stale `clear` after lists change (compliance risk).

### Added stories
- **1.4** Stand up yente + OpenSearch (opt-in `screening` profile), load OpenSanctions dataset, scheduled refresh.
- **2.6** `screen_entity` tool (match + threshold + decision + audit + tests + golden fixtures).
- *(→ #18: portfolio re-screen on `SanctionListUpdated` via NATS + n8n case workflow.)*

---

## Added — FR8 `lookup_lei` (GLEIF) + FR9 `screen_adverse_media` (GDELT)

### FR8 `lookup_lei`
- **Input:** `LeiInput { q: str }` *(LEI or company name)*
- **Output:** `LeiResult { lei, legal_name, legal_address, status, registration_status, parent_lei?, ultimate_parent_lei?, source: "GLEIF", fetched_at }`
- **Upstream:** GLEIF `api.gleif.org/api/v1/lei-records` (free, no key).

### FR9 `screen_adverse_media`
- **Input:** `AdverseMediaInput { name: str, months?: int }`
- **Output:** `AdverseMediaResult { signal: "none"|"review", articles: list[{ title, url, published, tone, domain }], source: "GDELT", fetched_at }`
- **Upstream:** GDELT Doc API (free, no key).
- **Governance:** **signal only — human-reviewed, never a decision**; RGPD (news about a person) → minimize + lawful basis in the compliance context; results are noisy → tone threshold + domain dedupe.

### Eval (added golden fixtures)
- **GLEIF:** a known LEI → expected legal name; a company name → correct LEI.
- **Adverse media:** a name with known coverage → ≥1 article above threshold; a clean/random name → `none`.

### Added stories
- **2.7** `lookup_lei` (GLEIF) · **2.8** `screen_adverse_media` (GDELT).
