# MISSION-008 — Token baseline (agent-ready tools, Priority 1)

- **Plan:** agent-ready MCP tools · **Mode:** Autonome · **Date:** 2026-12-10
- **Harness:** `bench/measure_tokens.py` → `bench/TOKENS.md` (regenerate: `uv run --with tiktoken python bench/measure_tokens.py`)

## Objective
Measure (not assert) the token footprint of `geocode_address`, `fx_convert`, `screen_entity`:
discovery (input schema), raw payload, minimized result. Tokenizer = tiktoken `o200k_base`
(GPT-4o/4.1 proxy; Claude differs ~±).

## Results
| tool | input-schema | raw (reduced fixture) | minimized result | host ×2 (structured+text) |
|------|-------------:|----------------------:|-----------------:|--------------------------:|
| `geocode_address` | 103 | 94 | 66 | 132 |
| `fx_convert` | 183 | 37 | 60 | 120 |
| `screen_entity` | 213 | 183 | 87 | 174 |

Real BAN payload = **666 B ≈ 2.3× the 285-B fixture** (Frankfurter already ~70 B).

## Findings (honest, some counter-intuitive)
1. My earlier **"~30 tokens" was optimistic** — real minimized results are **60–87 tokens**. Corrected.
2. **Minimization saves tokens only when raw is verbose** (`screen_entity` −52%; `geocode` big vs real BAN). **`fx_convert` grows** (37→60) — Frankfurter is already tiny, so its value is *determinism + typing + provenance*, not token savings.
3. **Discovery costs 103–213 tokens per tool** (~1k+ across 8 tools) — keep schemas/descriptions tight.
4. **Biggest avoidable waste:** the host forwards the result **twice** (`structured_content` + text) → ~2× result tokens → **Priority 4**.

## Scope note
Full agent-path metrics (task success, follow-up turns, tool-call counts) need a real agent =
**Project #2**. This mission measures the tool-layer footprint, which is the dominant, measurable lever now.

## Next (plan Priorities 2–6)
Define minimum-useful output + distinguish empty/failure (P2) · output allowlist + per-tool limits (P3) ·
verify host-forwarded representation, kill the ×2 duplication (P4) · separate calc/evidence/decision (P5) ·
gate rollout on cost+quality with a replay suite (P6).
