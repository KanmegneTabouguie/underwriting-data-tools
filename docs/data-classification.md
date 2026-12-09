# Data Classification — 🛡️ Underwriting Data Tool Server (#1)

- **Date:** 2026-12-06 · Companion to [threat-model.md](threat-model.md) · RGPD-aligned

Classify data **before** exposing it through MCP; apply **minimization** (return only
needed fields), **masking/hashing in logs**, short retention, no durable storage.

| Class | Examples in #1 | Handling |
|-------|----------------|----------|
| **Public** | FX rates, public holidays, weather/peril stats | no restriction |
| **Business** | company (SIREN/SIRET/NAF), LEI + hierarchy | min fields; cache ok |
| **Personal (PII · RGPD)** | risk-location **address**, person/sole-trader **names** | short TTL, **log a hash not the value**, no durable store |
| **Sensitive** | **sanctions/PEP status**, **adverse-media** on a person | in-perimeter only, **audit every access**, human-reviewed, strictest minimization |

**Per-tool data flows**
- `geocode_address` → input PII (address) → output normalized address + coords (PII).
- `lookup_company` / `lookup_lei` → business (occasionally personal for sole traders).
- `get_peril_exposure` / `fx_convert` / `list_public_holidays` → non-personal/public.
- `screen_entity` → input name (+DOB/country) → **sensitive** hits (which list, score).
- `screen_adverse_media` → input name → **sensitive** news signal.

**Controls**
- **Minimization:** output models return only required fields (no raw upstream passthrough).
- **Logging:** structured events log a **hash** of PII inputs, never the raw value; never log secrets.
- **Retention:** Redis short TTL; **no durable PII storage** (ADR-0004); screening results cached by `dataset_version` (ADR-0005).
- **Residency:** screening stays **in-perimeter** (self-host yente — ADR-0002); free APIs are EU/public.
- **Export:** #1 performs no bulk export; export tools (Level 4) are out of scope (#18/#20 with approval).
