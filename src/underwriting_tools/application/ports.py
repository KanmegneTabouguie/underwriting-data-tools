"""Cache and HTTP interfaces used by application adapters."""

from __future__ import annotations

from typing import Protocol

import httpx

from underwriting_tools.domain.screening import Hit, ScreenInput


class Cache(Protocol):
    """Key/value cache. Implementations are **best-effort** — a backend outage must
    degrade to a miss, never raise (ADR-0004)."""

    def get(self, key: str) -> bytes | None: ...

    def set(self, key: str, value: bytes, ttl: int) -> None: ...


class HttpPort(Protocol):
    async def get(
        self,
        url: str,
        params: dict[str, str] | None = None,
        *,
        tool: str,
        timeout: float = 5,
        ttl: int = 0,
        dataset_version: str = "",
        cache_namespace: str | None = None,
        public_cache_id: str | None = None,
        upstream: str | None = None,
    ) -> httpx.Response: ...


class ScreeningPort(Protocol):
    async def dataset_version(self) -> str: ...

    async def match(self, subject: ScreenInput) -> list[Hit]: ...
