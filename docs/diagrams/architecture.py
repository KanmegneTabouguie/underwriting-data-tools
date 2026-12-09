#!/usr/bin/env python3
"""
System design — 🛡️ Underwriting Data Tool Server (Project #1).

Diagram-as-code (mingrammer `diagrams` + Graphviz). Regenerate:
    python3 -m venv .venv && . .venv/bin/activate
    pip install "diagrams>=0.24,<0.25"      # + brew install graphviz
    python3 architecture.py                  # -> architecture.{png,svg}

Edge convention (same as shared-infra):
  - SOLID line = main request path
  - DASHED line = dependency / secondary flow (cache, telemetry, opt-in, cloud)
Every edge carries a VERB. Layout: LANDSCAPE (LR).
"""
# pyright: reportUnusedExpression=false
import os

from diagrams import Cluster, Diagram, Edge
from diagrams.custom import Custom
from diagrams.onprem.client import Users
from diagrams.onprem.compute import Server
from diagrams.onprem.inmemory import Redis
from diagrams.onprem.monitoring import Grafana
from diagrams.onprem.network import Internet
from diagrams.programming.language import Python

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)
# Custom() brand logos in ./logos/*.png (OTel reused from shared-infra; OpenSearch via
# Simple Icons). Built-in diagrams icons (Python, Redis, Grafana) are already brand logos;
# plain Server where no brand icon exists (yente), same convention as shared-infra.
LOGO = lambda n: os.path.join(BASE, "logos", f"{n}.png")  # noqa: E731

graph_attr = {
    "bgcolor": "white",
    "fontsize": "20",
    "fontname": "Helvetica",
    "labelloc": "t",
    "pad": "0.6",
    "nodesep": "0.45",
    "ranksep": "1.4",
    "splines": "spline",
}
node_attr = {"fontsize": "11", "fontname": "Helvetica"}
edge_attr = {"fontsize": "10", "fontname": "Helvetica", "color": "#555555"}
DASH = "dashed"

with Diagram(
    "Underwriting Data Tool Server (#1)   ·   solid = request path · dashed = dependency / telemetry",
    filename="architecture",
    outformat=["png", "svg"],
    show=False,
    direction="LR",
    graph_attr=graph_attr,
    node_attr=node_attr,
    edge_attr=edge_attr,
):
    agents = Users("Downstream agents\n#2 Quote · #7 Claims · #9 Due-diligence")

    with Cluster("underwriting-tools  (FastMCP · stdio)"):
        mcp = Python("MCP server\n(FastMCP)")
        with Cluster("domain tools"):
            risk = Server("risk-data\ngeocode · company\nperil · fx · holidays")
            comp = Server("compliance\nscreen_entity\nlookup_lei · adverse_media")
        client = Server("shared httpx client\ntimeout · retry · breaker")

    redis = Redis("Redis cache\nunderwriting:*")

    with Cluster("Screening engine  (opt-in · in-perimeter)"):
        yente = Server("yente\n(OpenSanctions match)")
        opensearch = Custom("OpenSearch\nindex", LOGO("opensearch"))

    apis = Internet(
        "Free external APIs\nBAN · Recherche d'entreprises\nOpen-Meteo · Frankfurter\nNager.Date · GLEIF · GDELT"
    )

    with Cluster("Observability"):
        otelcol = Custom("OTel Collector\n(local)", LOGO("opentelemetry"))
        grafana = Grafana("Grafana Cloud\nTempo · Mimir · Loki")

    # --- request path (solid) ---
    agents >> Edge(label="MCP call (stdio)") >> mcp
    mcp >> Edge(label="invoke") >> risk
    mcp >> Edge(label="invoke") >> comp
    risk >> Edge(label="fetch via") >> client
    comp >> Edge(label="fetch via") >> client
    client >> Edge(label="GET (cache-miss)") >> apis
    comp >> Edge(label="/match") >> yente
    yente >> Edge(label="query") >> opensearch

    # --- dependencies / telemetry (dashed) ---
    client >> Edge(style=DASH, label="cache get/set") >> redis
    mcp >> Edge(style=DASH, label="OTLP spans") >> otelcol
    otelcol >> Edge(style=DASH, label="export (one OTLP)") >> grafana
