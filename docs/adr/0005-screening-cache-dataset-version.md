# ADR-0005 — Screening cache keyed by dataset_version; invalidate on refresh

- **Status:** Accepted
- **Date:** 2026-12-06

## Context
A sanctions result is only valid for a given list snapshot. Serving a stale `clear`
after lists update is a **compliance risk** (a newly-listed entity would read clean).

## Decision
Cache screen results by `(entity_hash, dataset_version)`, short TTL. On dataset refresh,
`dataset_version` changes → old keys are naturally bypassed. **Never serve a `clear` from
an older `dataset_version`.**

## Consequences
- ＋ No stale clears after a list update.
- − Cache hit-rate drops right after each refresh (acceptable).

## Verification (QA)
A cached `clear` under version V is NOT returned once the engine advances to V+1.
