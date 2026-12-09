"""OpenTelemetry setup (observability layer).

Reads the standard OTEL_* env (OTEL_SERVICE_NAME, OTEL_RESOURCE_ATTRIBUTES,
OTEL_EXPORTER_OTLP_ENDPOINT) and exports OTLP/HTTP to the shared OTel Collector →
Grafana Cloud (architecture §7.3). **No-op when OTEL_EXPORTER_OTLP_ENDPOINT is unset**
so local/offline dev and CI need no collector.
"""

from __future__ import annotations

import os

_configured = False


def is_telemetry_enabled() -> bool:
    """True when an OTLP endpoint is configured (otherwise telemetry is a no-op)."""
    return bool(os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"))


def setup_telemetry() -> None:
    """Configure a TracerProvider + OTLP exporter from env; idempotent; no-op if disabled.

    `Resource.create()` reads OTEL_SERVICE_NAME + OTEL_RESOURCE_ATTRIBUTES; the OTLP
    exporter reads OTEL_EXPORTER_OTLP_ENDPOINT — so project isolation
    (`project=underwriting`) comes from the environment, not hard-coded here.
    """
    global _configured
    if _configured or not is_telemetry_enabled():
        return

    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    provider = TracerProvider(resource=Resource.create())
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
    _configured = True
