"""Generate the system-design diagram (docs/architecture.png) with icons.

Reproduce: uv run --with diagrams python docs/architecture_diagram.py
Needs the graphviz 'dot' binary (brew install graphviz).
"""

from diagrams import Cluster, Diagram, Edge
from diagrams.generic.network import Firewall
from diagrams.onprem.client import Users
from diagrams.onprem.compute import Server
from diagrams.onprem.inmemory import Redis
from diagrams.onprem.monitoring import Grafana
from diagrams.onprem.network import Internet

graph_attr = {
    "bgcolor": "white",
    "fontname": "Helvetica",
    "fontsize": "11",
    "pad": "0.5",
    "nodesep": "0.7",
    "ranksep": "1.0",
}
node_attr = {"fontname": "Helvetica", "fontsize": "11", "fontcolor": "#202124"}
edge_attr = {"fontname": "Helvetica", "fontsize": "10", "color": "#5f6368", "fontcolor": "#5f6368"}

with Diagram(
    "underwriting-tools: system design",
    filename="docs/architecture",
    outformat="png",
    show=False,
    direction="LR",
    graph_attr=graph_attr,
    node_attr=node_attr,
    edge_attr=edge_attr,
):
    host = Users("AI agent / MCP host\n(e.g. Project #2)")
    upstreams = Internet(
        "Public upstreams\nBAN . SIRENE . GLEIF . yente\nGDELT . Open-Meteo . Frankfurter . Nager"
    )

    with Cluster("underwriting-tools (MCP server, read-only)"):
        sec = Firewall("Security pipeline\ndeny-by-default . SSRF . authz")
        srv = Server("MCP stdio server\n8 typed tools")
        cache = Redis("Cache\n(Redis / in-memory)")
        obs = Grafana("OpenTelemetry\nto Grafana")
        sec >> srv
        srv >> Edge(style="dashed", label="cache-first") >> cache
        srv >> Edge(style="dashed", label="spans / metrics") >> obs

    host >> Edge(label="MCP stdio: list / call tools") >> sec
    srv >> Edge(label="read-only . minimized + provenance") >> upstreams
