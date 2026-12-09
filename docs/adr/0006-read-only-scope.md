# ADR-0006 — Read-only scope for #1 (no writes/actions)

- **Status:** Accepted
- **Date:** 2026-12-06

## Context
#1 is the tool/data layer. Write-actions (create cases, update records) carry higher
blast radius and need human-in-the-loop — concerns that belong to later projects.

## Decision
Every #1 tool is a **read-only query**. No side-effecting/write tools. Write-actions
arrive in #18 (cases) and #20 (back-office) with explicit human-in-the-loop.

## Consequences
- ＋ Lower blast radius; simpler security/auth story for #1.
- − Some workflows wait for later projects.

## Verification (QA)
No tool performs a mutating external call (POST/PUT/DELETE) in #1.
