# Concept — OpenTelemetry basics (OTLP · resource attributes · env-driven)

**OpenTelemetry (OTel)** is a vendor-neutral standard for emitting **traces, metrics, logs**.
You instrument once; a collector routes to any backend.

## The pieces (as wired here)
| Piece | Role |
|-------|------|
| **TracerProvider** | the factory that produces tracers/spans |
| **Resource** | identity attached to every signal — `service.name`, `project`, `deployment.environment` |
| **Exporter** (`OTLPSpanExporter`) | sends spans over **OTLP** (HTTP :4318 / gRPC :4317) |
| **BatchSpanProcessor** | buffers + ships spans in batches (efficiency) |
| **Collector** | receives OTLP, routes per signal → Tempo/Mimir/Loki (see architecture §7.3) |

## Env-driven config (why no hard-coding)
The SDK reads standard env vars, so the **same code** behaves per-environment:
- `OTEL_SERVICE_NAME` → `service.name`
- `OTEL_RESOURCE_ATTRIBUTES=project=underwriting,deployment.environment=local` → extra attrs
- `OTEL_EXPORTER_OTLP_ENDPOINT` → where to send (unset here ⇒ we **no-op**)

`Resource.create()` auto-reads the first two; the exporter reads the third. **Project
isolation** (`project=underwriting`) is therefore configuration, not code.

## Gotcha
If you emit *everything* (every health/PG/Redis span) you can blow a free-tier quota —
shared-infra keeps app spans scoped and LLM traces on a separate path (Langfuse). Emit
what you'll actually look at.

See also: [graceful-degradation](graceful-degradation.md) · architecture §7.3 (signal→storage wiring).
