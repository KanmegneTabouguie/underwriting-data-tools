# ADR-0003 — Screening outputs are alerts, human-adjudicated (SoD / oversight)

- **Status:** Accepted
- **Date:** 2026-12-06

## Context
Sanctions/PEP/adverse-media screening is governed by **LCB-FT / AML** and feeds
**high-risk AI systems downstream** (the AI Act applies to those agents, not to this
deterministic tool). A match can lead to refusing a client; automated rejection would
breach human-oversight obligations (AML now, and the AI Act once an AI system decides).

## Decision
`screen_entity` and `screen_adverse_media` return `decision = review | clear` **as
alerts**. The tools **never auto-reject / auto-decide**. Adjudication is a **human
action** in a separate context (#18). **Separation of duties:** the component that
flags is barred from being the approver; the flagging identity is never the adjudicator.

## Consequences
- ＋ Compliant human oversight; auditable; mirrors SoD in regulated workflows.
- − Requires a downstream human/workflow (built in #18).

## Verification (QA)
No code path turns a `review` into an automatic rejection; every screen writes an audit
record; adjudication endpoints (future #18) reject the flagging principal as approver.
