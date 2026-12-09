# ADR-0002 — Self-hosted in-perimeter screening, gated OFF by default

- **Status:** Accepted · **gate default OFF** · reversible
- **Date:** 2026-12-06

## Context
Sanctions/PEP screening (`screen_entity`) processes **personal + sensitive** data
(RGPD). A hosted screening API would send client PII out of perimeter. Self-hosting
(**yente + OpenSearch**) keeps it in-perimeter but costs RAM on a 16 GB Mac. The
engine is therefore **not always needed**.

## Decision
Self-host **yente + OpenSearch**, in-perimeter. Put the engine behind an **opt-in
feature gate** `SCREENING_ENABLED` (**default `false`**). When disabled, `screen_entity`
returns a typed error: `"screening disabled — opt-in profile (ADR-0002)"` (no 500).
**Parked + reversible** — flip the flag + bring up the `screening` compose profile.

## Consequences
- ＋ No client PII leaves the host (RGPD); RAM consumed only when enabled.
- − `screen_entity` unavailable until the profile is up (by design).
- OpenSanctions data is free for self-host/non-commercial; **commercial use needs a licence** (tracked).

## Verification (QA)
With `SCREENING_ENABLED=false`, `screen_entity` returns the documented typed error (not a crash);
with it `true` + profile up, a known listed entity returns a hit.
