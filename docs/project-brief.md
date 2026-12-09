# Project Brief — 🛡️ Underwriting Data Tool Server

- **BMAD role:** Analyst
- **Project:** #1 (Level 0 — Foundations)
- **Date:** 2026-12-06
- **Status:** draft → PO-validated gate pending
- **Type:** ⚙️ shared infrastructure component (the reusable MCP tool layer)

## Problem / why this exists

Later insurance agents — #2 Quote assistant, #7 Claims-triage MAS, #9 Company
due-diligence — all need reliable, typed access to the same external **risk-data
capabilities** (where is the risk located? is the counterparty a real legal entity?
what is the peril exposure?). If every agent re-integrates raw REST APIs, we get
duplication, inconsistent error handling, and no shared observability or caching.

**This project builds ONE MCP tool server** that exposes those capabilities as
*domain tools*. It is the first piece of the reusable spine; nothing here is an
agent — it is the tool layer agents consume.

## Bounded context

**Risk Data** (within the Insurance domain), upstream of **Underwriting**. It owns
*read-only enrichment* of a quote/underwriting request with external signals. It does
**not** own pricing, policy issuance, or decisions — those are downstream contexts.

## Ubiquitous language

| Term | Meaning here |
|------|--------------|
| **Risk location** | the address/coordinates of the insured thing (property, site) |
| **Geocode** | resolve a free-text address → normalized address + lat/lon + INSEE code |
| **Legal entity** | a company identified by **SIREN** (9 digits) / **SIRET** (14, an establishment) |
| **Peril** | a cause of loss (flood, storm, heat); here proxied by weather/climate signals |
| **Exposure** | quantified susceptibility of a risk location to a peril |
| **Sum insured** | the monetary amount at risk (may be multi-currency → needs FX) |
| **Quote context** | the enriched bundle of risk-data a downstream agent reasons over |

## Capabilities & the downstream events they inform

This layer exposes **queries** (no state change). DDD-honest: queries aren't domain
events, but they *inform* events raised by downstream contexts:

| Tool (query) | Informs downstream event |
|--------------|--------------------------|
| `geocode_address` | `RiskLocationGeocoded` |
| `lookup_company` | `CounterpartyResolved` |
| `get_peril_exposure` | `PerilExposureAssessed` |
| `fx_convert` | `SumInsuredNormalized` |
| `list_public_holidays` | (ops/date logic, optional) |

## Scope

**In:** 4–5 read-only tools over **free, mostly no-auth** APIs; an MCP server exposing
them with JSON schemas; Pydantic I/O; mocked unit tests + golden-fixture contract
tests; CI; OTel tracing; Redis caching.

**Out:** no writes/actions; no auth-gated APIs (e.g. API Entreprise); no agent/LLM
logic (that is #2); no UI; no persistence beyond a short-TTL cache.

## Consumers (stakeholders)

#2 Quote assistant (primary), #7 Claims-triage MAS, #9 Company due-diligence,
#18 Compliance MAS.

## Success criteria

A downstream agent can discover and call each tool over MCP; every tool is typed,
input-validated, error-handled, cached, traced, and covered by tests that pass in CI
with **no live network calls**.

## Risks & assumptions

- **Geographic scope:** BAN and Recherche d'entreprises are **France-only**. Document
  this; non-FR addresses/companies are out of scope for now.
- **Rate limits / availability:** free APIs throttle. Mitigation = Redis cache + a
  polite client (User-Agent, backoff). No hard SLA.
- **Data licence / commercial use:** verify each API's licence before any production
  use (BAN = open; Open-Meteo = free non-commercial tiers exist — check).
- **PII:** a policyholder's address *is* personal data (RGPD). Mitigation = short cache
  TTL, log only what's necessary, no long-term storage. Lawful basis is asserted by the
  downstream underwriting context, not here.

## Links

Roadmap: `../../../ROADMAP.md` (Project #1). Platform: shared-infra. Next docs:
[prd.md](prd.md), [architecture.md](architecture.md).

---

## Added capability — Counterparty screening (sanctions / PEP / watchlist)

Insurance CDD / LCB-FT requires screening clients & counterparties against sanctions,
PEP and watchlists in real time. We add a **real-time single-entity screen** as a tool
here; portfolio-wide + ongoing ("perpetual KYC") monitoring grows in **#18**.

**Engine:** self-hosted **yente + OpenSanctions** (OFAC / EU / UN / UK + PEP),
**in-perimeter** — client PII never leaves the host (RGPD).

### Ubiquitous language (additions)
| Term | Meaning |
|------|---------|
| **Sanctioned entity** | person/org on an official sanctions list (OFAC/EU/UN/UK) |
| **PEP** | Politically Exposed Person (higher-risk by role) |
| **Watchlist** | any screened list (sanctions, PEP, crime, …) |
| **Hit / Alert** | a candidate match above the score threshold |
| **Match score** | fuzzy-match confidence (name/DOB/country/entity) |
| **False positive** | a hit that human review clears |
| **Adjudication** | the human decision on a hit (clear / escalate) |

### Capability → event
| `screen_entity` | informs `CounterpartyScreened` / `SanctionHitDetected` |

### Scope
- **In (here):** real-time single-entity screening tool — scored hits + a `clear`/`review` decision + an audit record.
- **Out (→ #18):** portfolio batch re-screening, ongoing monitoring on list updates, case management / false-positive workflow.

### Added risks
- **Licence:** OpenSanctions data is free for non-commercial / self-host; **commercial use needs a licence** — verify before production.
- **Sensitive data (RGPD):** sanctions/PEP status is sensitive → in-perimeter only, audit every screen, minimize retention.
- **RGPD + LCB-FT/AML bind here; the AI Act applies *downstream*** (to the agents that use these results, not to this deterministic tool). A screen can lead to refusing a client → **alerts are for human adjudication, never auto-decisions**, and must be explainable (which list, what matched).
- **Infra:** yente needs **OpenSearch** (RAM on the 16 GB Mac) → opt-in service.

### Added tools — entity resolution & adverse media
- **`lookup_lei` (GLEIF)** — resolve a company to its **LEI** (ISO 17442) + legal name/
  address, status, and **corporate hierarchy** (parent / ultimate parent) → strengthens
  counterparty resolution & beneficial-ownership context. Free API, no key.
- **`screen_adverse_media` (GDELT)** — scan global news for **adverse media** on an
  entity → a risk *signal*, human-reviewed, **alert-not-decision** (same governance as
  sanctions). Free API, no key.

**Language (additions):** LEI, adverse media (negative news), beneficial owner.
**Events:** `lookup_lei` → `CounterpartyResolved` (with hierarchy); `screen_adverse_media`
→ `AdverseMediaFlagged`.
