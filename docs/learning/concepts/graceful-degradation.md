# Concept — graceful degradation (best-effort dependencies)

**A non-essential dependency failing should degrade the system, not break it.** A cache,
a telemetry exporter, an adverse-media signal — none are the source of truth, so a failure
in them must not propagate into a user-facing error.

## The pattern (as used here)
```python
def get(self, key: str) -> bytes | None:
    try:
        return self._client.get(self._key(key))
    except Exception:          # best-effort
        log.warning("cache get failed; degrading to miss")
        return None            # a miss, not a crash
```
- **Identify essential vs best-effort** dependencies. Cache/telemetry = best-effort; the
  upstream API's *answer* (for a read tool) = essential.
- **Wrap best-effort calls**, log the failure (so it's visible — silent swallowing hides
  outages), and return a safe default (miss / no-op).
- **Fail *closed* for security, fail *open* for availability extras** — note the contrast with
  the security pipeline (ADR-0008), which must **deny** on failure. Choose per dependency.

## Why it matters here
A Redis blip must not turn every tool call into an error (ADR-0004). Proven at runtime in
MISSION-002: with Redis unreachable, `get` → `None`, `set` → no-op, no exception.

## Trade-off
Swallowing errors can **hide** a real outage → always **log + emit a metric** (story 3.2/#22
add a `cache_hit`/error signal) so "silently degraded for a week" can't happen.

See also: [opentelemetry-basics](opentelemetry-basics.md), security [ADR-0008](../../adr/0008-deny-by-default-fail-closed.md) (the opposite choice: fail-closed).
