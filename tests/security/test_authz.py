"""Authorization seam (RBAC-ready): Principal + ScopeAuthorizer."""

from __future__ import annotations

from underwriting_tools.security.authz import (
    ALL_READ_SCOPES,
    Principal,
    ScopeAuthorizer,
    stdio_principal,
)


def test_stdio_principal_holds_all_read_scopes() -> None:
    p = stdio_principal()
    assert p.kind == "stdio"
    assert p.scopes == ALL_READ_SCOPES
    assert p.subject.startswith("stdio:uid:")


def test_principal_has_scope() -> None:
    p = Principal(subject="s", kind="user", scopes=frozenset({"a"}))
    assert p.has_scope("a")
    assert not p.has_scope("b")


def test_authorizer_allows_held_scope() -> None:
    authz = ScopeAuthorizer()
    p = Principal(subject="svc", kind="service", scopes=frozenset({"riskdata:read"}))
    assert authz.authorize(p, "riskdata:read") is True


def test_authorizer_denies_missing_scope() -> None:
    # A principal scoped to risk-data only must NOT reach screening — this is the
    # enterprise RBAC enforcement the pipeline runs (permissive on stdio, real at #21).
    authz = ScopeAuthorizer()
    p = Principal(subject="svc", kind="service", scopes=frozenset({"riskdata:read"}))
    assert authz.authorize(p, "screening:read") is False
