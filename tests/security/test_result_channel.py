"""Priority 4 — result channel: forward one useful representation."""

from __future__ import annotations

import pytest

from underwriting_tools.security.pipeline import SecurityPipeline


def _pipeline(monkeypatch: pytest.MonkeyPatch, channel: str | None) -> SecurityPipeline:
    if channel is None:
        monkeypatch.delenv("UNDERWRITING_RESULT_CHANNEL", raising=False)
    else:
        monkeypatch.setenv("UNDERWRITING_RESULT_CHANNEL", channel)
    return SecurityPipeline()


def test_default_sends_both(monkeypatch: pytest.MonkeyPatch) -> None:
    r = _pipeline(monkeypatch, None).render({"a": 1}, '{"a":1}')
    assert r.structured_content == {"a": 1}
    assert r.content and r.content[0].text == '{"a":1}'  # host-compat text fallback present


def test_structured_only_drops_text_duplicate(monkeypatch: pytest.MonkeyPatch) -> None:
    r = _pipeline(monkeypatch, "structured").render({"a": 1}, '{"a":1}')
    assert r.structured_content == {"a": 1}
    assert r.content == []  # no duplicate text → ~half the result tokens


def test_text_only(monkeypatch: pytest.MonkeyPatch) -> None:
    r = _pipeline(monkeypatch, "text").render({"a": 1}, '{"a":1}')
    assert r.structured_content is None
    assert r.content[0].text == '{"a":1}'
