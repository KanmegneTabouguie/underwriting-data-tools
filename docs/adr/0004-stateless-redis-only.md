# ADR-0004 — Stateless service; Redis cache only (no relational DB)

- **Status:** Accepted · reversible
- **Date:** 2026-12-06

## Context
#1 is read-only enrichment — it owns no entity to persist. A relational DB would add
migration + ops surface for no benefit.

## Decision
No project Postgres (skip `new-project-db.sh`). **Redis cache only**, best-effort (tools
work if Redis is down), short TTL on PII-bearing keys. History belongs to consumers / #18.

## Consequences
- ＋ No schema/migration; horizontal scale is trivial (stateless).
- − No local history (by design).
- Reversible: add a DB later if a project-owned entity appears.

## Verification (QA)
No DB connection in the codebase; Redis outage degrades gracefully (cache miss, tool still returns).
