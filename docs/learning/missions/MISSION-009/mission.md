# MISSION-009 — One useful result representation (agent-ready Priority 4)

- **Plan:** agent-ready MCP tools, Priority 4 · **Mode:** Autonome · **Date:** 2026-12-10

## Objective
Stop the server forwarding the result **twice** (the measured ×2 waste), and make ambiguous
result fields self-explaining.

## What was found + changed
- **Verified** the pipeline emitted the result on **both** channels — `structured_content`
  *and* a text fallback carrying the same JSON → the model could receive it twice.
- **`UNDERWRITING_RESULT_CHANNEL`** (pipeline `render()`): `both` (default, host-compat) ·
  `structured` · `text`. A single channel **≈ halves result tokens** (geocode 132 → 66).
- **Concise descriptions** for `geocode_address`, `fx_convert`, `screen_entity` now explain the
  ambiguous codes/statuses the agent interprets — INSEE commune code, 0-1 `score`/`match_score`,
  `decision=review|clear`, `datasets`, `matched_fields` — placed in the **tool description**
  (advertised to the model) rather than fattening per-field schemas.

## Result `[verified]`
ruff + mypy --strict green; **106 tests** (+3 channel tests). Default behaviour unchanged
(both channels) → no host-compat break; existing tests green. Token effect measured:
`both` 132 vs one channel 66 (~50% of result tokens).

## Honest boundary
Whether the model actually sees one or two representations is ultimately **host-dependent**;
the server now gives a deployment the knob to force one for a structured-aware host. Measuring
the *end-to-end* model-facing request needs a real agent/host = **Project #2**.
