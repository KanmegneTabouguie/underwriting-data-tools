"""Authorization seam (RBAC/ABAC-ready), enforced permissively on stdio.

Identity-based authZ — OAuth principals, per-tenant RBAC/ABAC, object-level checks — is a
**boundary concern** for the HTTP / multi-tenant deployment (#21 marketplace, #24 gateway),
not for a local single-caller stdio server (ADR-0011). Here there is one execution-context
principal granted all read scopes, so this layer is **present and tested but does not yet
restrict**. The seam means turning on real enforcement at #21 is *configuration, not a rewrite*:
a real principal (from OIDC claims/roles) simply carries a subset of scopes.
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

    `scopes` are the granted capabilities (RBAC); `roles` are reserved for the HTTP
    boundary, where roles/claims map to scopes. `attributes` support ABAC policies later.
    """

    subject: str
    kind: Literal["stdio", "service", "user"]
    scopes: frozenset[str] = field(default_factory=frozenset)
    roles: frozenset[str] = field(default_factory=frozenset)
    attributes: dict[str, str] = field(default_factory=dict)

    def has_scope(self, scope: str) -> bool:
        return scope in self.scopes


def stdio_principal() -> Principal:
    """The single local caller of a stdio server, granted all read scopes."""
    return Principal(subject=f"stdio:uid:{os.getuid()}", kind="stdio", scopes=ALL_READ_SCOPES)


class Authorizer(Protocol):
    """Decides whether `principal` may invoke a tool requiring `scope`.

    `context` carries request attributes (tenant, resource owner, …) for ABAC policies.
    """

    def authorize(
        self, principal: Principal, scope: str, context: dict[str, object] | None = None
    ) -> bool: ...


class ScopeAuthorizer:
    """Default RBAC check: the principal must hold the required scope.

    At #21, a real principal (from OIDC) carries only the scopes its roles/claims grant,
    so this same call starts denying — no pipeline change required.
    """

    def authorize(
        self, principal: Principal, scope: str, context: dict[str, object] | None = None
    ) -> bool:
        return principal.has_scope(scope)
