"""Authorization seam (RBAC/ABAC-ready), enforced permissively on stdio.

Identity-based authZ — OAuth principals, per-tenant RBAC/ABAC, object-level checks — is a
**boundary concern** for the HTTP / multi-tenant deployment (#21 marketplace, #24 gateway),
not for a local single-caller stdio server (ADR-0011). Here there is one execution-context
principal granted all read scopes, so this layer is **present and tested but does not yet
restrict**. The seam means turning on real enforcement at #21 is *configuration, not a rewrite*:
a real principal (from OIDC claims/roles) simply carries a subset of scopes.

`UNDERWRITING_ALLOWED_TOOLS` is modelled as the Principal's `allowed_tools` and evaluated by
the **same** `Authorizer` as scopes — one authorization decision, not two scattered checks.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Literal, Protocol

RISKDATA_READ = "riskdata:read"
SCREENING_READ = "screening:read"
ALL_READ_SCOPES = frozenset({RISKDATA_READ, SCREENING_READ})


@dataclass(frozen=True)
class Principal:
    """Who is calling. On stdio: the OS execution-context identity.

    `scopes` are granted capabilities (RBAC); `roles` map to scopes at the HTTP boundary;
    `attributes` support ABAC policies. `allowed_tools` is a per-tool allow-list
    (None = every tool; a set restricts — an empty set denies all).
    """

    subject: str
    kind: Literal["stdio", "service", "user"]
    scopes: frozenset[str] = field(default_factory=frozenset)
    roles: frozenset[str] = field(default_factory=frozenset)
    attributes: dict[str, str] = field(default_factory=dict)
    allowed_tools: frozenset[str] | None = None

    def has_scope(self, scope: str) -> bool:
        return scope in self.scopes

    def may_use_tool(self, tool: str) -> bool:
        return self.allowed_tools is None or tool in self.allowed_tools


def _allowed_tools_from_env() -> frozenset[str] | None:
    """Parse UNDERWRITING_ALLOWED_TOOLS → a tool allow-list (unset = all; empty = deny all)."""
    env = os.getenv("UNDERWRITING_ALLOWED_TOOLS")
    if env is None:
        return None
    return frozenset(s.strip() for s in env.split(","))


def stdio_principal() -> Principal:
    """The single local caller of a stdio server: all read scopes; tools per env allow-list."""
    return Principal(
        subject=f"stdio:uid:{os.getuid()}",
        kind="stdio",
        scopes=ALL_READ_SCOPES,
        allowed_tools=_allowed_tools_from_env(),
    )


class Authorizer(Protocol):
    """Decides whether `principal` may invoke `tool` (which requires `scope`).

    `context` carries request attributes (tenant, resource owner, …) for ABAC policies.
    """

    def authorize(
        self,
        principal: Principal,
        tool: str,
        scope: str,
        context: dict[str, object] | None = None,
    ) -> bool: ...


class ScopeAuthorizer:
    """Default check: the principal must be permitted the tool **and** hold its scope.

    At #21 a real principal (from OIDC) carries only the scopes its roles/claims grant,
    so this same call starts denying — no pipeline change required.
    """

    def authorize(
        self,
        principal: Principal,
        tool: str,
        scope: str,
        context: dict[str, object] | None = None,
    ) -> bool:
        return principal.may_use_tool(tool) and principal.has_scope(scope)
