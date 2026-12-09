# ADR-0001 — MCP transport: stdio first

- **Status:** Accepted (pre-implementation) · reversible
- **Date:** 2026-12-06

## Context
#2 (Quote assistant) will consume these tools. HTTP transport adds Traefik routing +
Authentik auth + deployment surface; stdio lets a consumer spawn the server directly.

## Decision
Expose the MCP server over **stdio** for v1. Keep transport pluggable. Defer **HTTP
(behind Traefik + Authentik)** until multiple or remote consumers need it.

## Consequences
- ＋ Simplest integration for #2; no network/auth surface in #1.
- − Single-host, no remote access yet.
- Reversible: transport is a seam; switching to HTTP changes only the entrypoint.

## Verification (QA)
`python -m underwriting_tools` starts a stdio MCP server; discovery test passes over stdio.
