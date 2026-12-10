"""Authorization seam (RBAC-ready): Principal + ScopeAuthorizer — scopes AND tool allow-list."""

from __future__ import annotations

import pytest

from underwriting_tools.security.authz import (
    ALL_READ_SCOPES,
    Principal,
    ScopeAuthorizer,
    stdio_principal,
)


def test_stdio_principal_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("UNDERWRITING_ALLOWED_TOOLS", raising=False)
    p = stdio_principal()
    assert p.kind == "stdio"
    assert p.scopes == ALL_READ_SCOPES
    assert p.allowed_tools is None  # unset env → every tool permitted
    assert p.subject.startswith("stdio:uid:")


def test_stdio_principal_tool_allow_list_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("UNDERWRITING_ALLOWED_TOOLS", "fx_convert, lookup_lei")
    assert stdio_principal().allowed_tools == frozenset({"fx_convert", "lookup_lei"})


def test_authorizer_checks_scope() -> None:
    authz = ScopeAuthorizer()
    p = Principal(subject="svc", kind="service", scopes=frozenset({"riskdata:read"}))
    assert authz.authorize(p, "fx_convert", "riskdata:read") is True
    assert authz.authorize(p, "screen_entity", "screening:read") is False  # scope not held


def test_authorizer_checks_tool_allow_list() -> None:
    # Holds the scope, but the allow-list permits only fx_convert → lookup_lei denied.
    authz = ScopeAuthorizer()
    p = Principal(
        subject="svc",
        kind="service",
        scopes=frozenset({"riskdata:read"}),
        allowed_tools=frozenset({"fx_convert"}),
    )
    assert authz.authorize(p, "fx_convert", "riskdata:read") is True
    assert authz.authorize(p, "lookup_lei", "riskdata:read") is False


def test_empty_allow_list_denies_all() -> None:
    authz = ScopeAuthorizer()
    p = Principal(subject="s", kind="stdio", scopes=ALL_READ_SCOPES, allowed_tools=frozenset())
    assert authz.authorize(p, "fx_convert", "riskdata:read") is False
