# Low-Level Design (LLD) — 🛡️ Underwriting Data Tool Server (#1)

- **Date:** 2026-12-06 · **Drills down from:** [architecture.md](architecture.md) (HLD)
- **Method:** LLD 6-step ([ref](https://www.geeksforgeeks.org/system-design/what-is-low-level-design-or-lld-learn-system-design/)) — classes, interfaces, methods, relationships, data structures, patterns, error handling.
- **Structure:** hexagonal + secure-layered ([ADR-0007](adr/0007-architecture-style.md), [ADR-0009](adr/0009-secure-layered-architecture.md)).

## 1. Class model (UML)

![LLD class model](diagrams/lld-class.png)

| Layer | Classes / interfaces | Responsibility |
|-------|----------------------|----------------|
| **mcp_server** | `Server`, `ToolRegistry` | transport/stdio, discovery, dispatch (Factory) |
| **security** | `SecurityPipeline`, `InputValidator`, `Authorizer`, `RateLimiter`, `OutputFilter`, `Principal` | the fail-closed pipeline (Chain) |
| **application** | `ToolUseCase` (abstract) + one per tool | orchestrate a tool's use-case (Strategy) |
| **ports** | `HttpPort`, `CachePort`, `ScreeningPort`, `TelemetryPort`, `AuditPort` | abstractions the core depends on (DIP) |
| **domain** | `GeocodeResult`, `ScreenResult`, `Hit`, `LeiResult`, … | immutable typed results (Value Objects) |
| **infrastructure** | `ResilientHttpClient`+`CircuitBreaker`, `BanAdapter`…, `YenteAdapter`, `RedisCacheAdapter`, `OTelAdapter`, `AuditLogger` | implement ports (Adapter + Decorator) |
| **errors** | `ToolError` → `ValidationError`/`UpstreamError`/`NotFoundError`/`ScreeningDisabledError`/`RateLimitedError` | typed failures (fail-closed) |

## 2. Interfaces (ports)

```python
class HttpPort(Protocol):
    async def get(self, url: str, params: dict) -> Response: ...
class CachePort(Protocol):
    async def get(self, key: str) -> bytes | None: ...
    async def set(self, key: str, value: bytes, ttl: int) -> None: ...
class ScreeningPort(Protocol):
    async def match(self, query: ScreenQuery) -> list[Hit]: ...
class TelemetryPort(Protocol):
    def span(self, name: str, attrs: dict) -> AbstractContextManager: ...
class AuditPort(Protocol):
    def record(self, event: AuditEvent) -> None: ...
```

## 3. Key classes (attributes · methods)

```python
class ToolUseCase(ABC):                 # Strategy
    name: str
    async def execute(self, raw_args: dict, ctx: CallContext) -> BaseModel: ...

class ResilientHttpClient(HttpPort):    # Adapter + Decorator
    _breakers: dict[str, CircuitBreaker]
    _cache: CachePort
    _telemetry: TelemetryPort
    async def get(self, url, params) -> Response   # timeout → retry → breaker → cache → span

class CircuitBreaker:                    # state machine (see §5)
    state: Literal["closed","open","half_open"]
    failures: int; opened_at: float | None
    def allow(self) -> bool
    def on_success(self) -> None
    def on_failure(self) -> None

class SecurityPipeline:                  # Chain of Responsibility, fail-closed
    steps: list[Step]  # validate → authorize → rate-limit → execute → filter → audit
    async def handle(self, call: ToolCall) -> BaseModel
```

## 4. Sequence diagrams (UML)

**Read-only tool call** (security pipeline + cache):

![LLD sequence — tool call](diagrams/lld-seq-tool.png)

**Gated screening** (in-perimeter, alert-not-decision):

![LLD sequence — screening](diagrams/lld-seq-screen.png)

## 5. State machine — CircuitBreaker (per upstream)

![LLD state — circuit breaker](diagrams/lld-state-breaker.png)

## 6. Data structures

| Structure | Shape | Notes |
|-----------|-------|-------|
| Cache key | `underwriting:<tool>:<sha256(args)>` | PII → hashed in the key, short TTL |
| Screening cache key | `underwriting:screen:<hash>:<dataset_version>` | invalidated on refresh (ADR-0005) |
| Breaker registry | `dict[host → (state, failures, opened_at)]` | per-upstream isolation |
| Rate limiter | token-bucket / sliding-window per `principal.id` | concurrency + rate |
| Audit event | `{principal, tool, args_hash, decision, outcome, latency_ms, ts}` | allowed **and** denied |

## 7. Design patterns → where

| Pattern | Applied |
|---------|---------|
| **Ports & Adapters** | ports (§2) + infrastructure adapters |
| **Adapter** | each external API, cache, screening, telemetry |
| **Decorator** | `ResilientHttpClient` wraps base call with timeout/retry/breaker/cache/span |
| **Strategy** | `ToolUseCase` per tool |
| **Factory** | `ToolRegistry` builds + registers tools/schemas on the MCP server |
| **Circuit Breaker** | `CircuitBreaker` (resilience) |
| **Chain of Responsibility** | `SecurityPipeline` steps |
| **Value Object** | immutable Pydantic result models |

## 8. Error handling

```
ToolError (base, fail-closed → surfaced as an MCP tool error, no stack leak)
 ├─ ValidationError          # bad/extra args, out-of-range            (fail before I/O)
 ├─ UpstreamError            # upstream 4xx / malformed                (no retry)
 ├─ NotFoundError            # empty / no match
 ├─ ScreeningDisabledError   # SCREENING_ENABLED=false (ADR-0002)
 └─ RateLimitedError         # quota/concurrency exceeded
```
Mapping: timeout/5xx → retry (≤2, backoff) → breaker opens → `UpstreamError`; any
pipeline check failure → **deny** (fail-closed, ADR-0008). Errors carry a safe message;
the agent decides retry / abstain / ask-user.

## 9. OOP & SOLID
Encapsulation (adapters hide I/O), abstraction (ports), polymorphism (`ToolUseCase`
subclasses). **SRP** one module/class per tool · **OCP** new tool = new adapter/use-case,
no core change · **LSP** use-cases interchangeable via base · **ISP** small ports ·
**DIP** core depends on ports, not concretions.

> **Consistency:** these classes/diagrams are the contract for the Dev↔QA cycle; QA
> verifies code matches this LLD (and the ADRs). Regenerate UML: `plantuml -tpng diagrams/lld-*.puml`.
