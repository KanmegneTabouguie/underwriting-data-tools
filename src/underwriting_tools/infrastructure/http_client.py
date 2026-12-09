"""Shared GET client for public data adapters. The caller owns the async HTTP session."""

import asyncio
import hashlib
import json
import logging
import time
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime

import httpx
from opentelemetry import trace

from underwriting_tools.application.ports import Cache
from underwriting_tools.domain.errors import CircuitOpenError, UpstreamError

log = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)
_private_request = ContextVar("underwriting_http_request", default=False)


def _omit_private_request(record: logging.LogRecord) -> bool:
    # httpx's INFO request line contains the unredacted query string.
    return not _private_request.get()


logging.getLogger("httpx").addFilter(_omit_private_request)


@dataclass
class CircuitBreaker:
    threshold: int
    cooldown: float
    clock: Callable[[], float]
    failures: int = 0
    opened_at: float | None = None
    probing: bool = False
    generation: int = 0

    def admit(self) -> int:
        if self.opened_at is not None:
            if self.probing or self.clock() - self.opened_at < self.cooldown:
                raise CircuitOpenError("circuit_open")
            self.probing = True
        return self.generation

    def finish(self, generation: int, healthy: bool) -> None:
        if generation != self.generation:
            return  # A newer outage superseded this in-flight request.
        self.failures = 0 if healthy else self.failures + 1
        if self.probing or self.failures >= self.threshold:
            self.opened_at = None if healthy else self.clock()
            self.probing = False
            self.generation += 1


class ResilientHttpClient:
    def __init__(
        self,
        client: httpx.AsyncClient,
        cache: Cache,
        *,
        threshold: int = 3,
        cooldown: float = 30,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if threshold < 1 or cooldown < 0:
            raise ValueError("invalid breaker settings")
        self.client = client
        self.cache = cache
        self.threshold = threshold
        self.cooldown = cooldown
        self.clock = clock
        self.breakers: dict[str, CircuitBreaker] = {}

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
    ) -> httpx.Response:
        request = self.client.build_request(
            "GET",
            url,
            params=sorted(params.items()) if params else None,
            timeout=timeout,
            headers={"User-Agent": "underwriting-tools/0.1 (public data lookup)"},
        )
        host = request.url.host
        identity = json.dumps([str(request.url), dataset_version, request.headers.multi_items()])
        digest = hashlib.sha256(identity.encode()).hexdigest()
        key = f"{cache_namespace or tool}:{public_cache_id or digest}"
        started = self.clock()
        hit = False
        status = "error"
        with tracer.start_as_current_span(
            "upstream.get", record_exception=False, set_status_on_exception=False
        ) as span:
            try:
                if ttl > 0:
                    cached = await asyncio.to_thread(self.cache.get, key)
                    if cached is not None:
                        try:
                            meta, body = cached.split(b"\n", 1)
                            code, headers, *timestamp = json.loads(meta)
                            response = httpx.Response(
                                code, headers=headers, content=body, request=request
                            )
                            if timestamp:
                                response.extensions["fetched_at"] = datetime.fromisoformat(
                                    timestamp[0]
                                )
                        except (TypeError, ValueError):
                            pass
                        else:
                            hit = True
                            status = str(code)
                            return response
                breaker = self.breakers.setdefault(
                    host, CircuitBreaker(self.threshold, self.cooldown, self.clock)
                )
                response = await self._fetch(request, breaker)
                fetched_at = datetime.now(UTC)
                response.extensions["fetched_at"] = fetched_at
                status = str(response.status_code)
                if ttl > 0:
                    headers = {
                        k: v
                        for k, v in response.headers.items()
                        if k in {"content-type", "etag", "last-modified"}
                    }
                    meta = json.dumps(
                        [response.status_code, headers, fetched_at.isoformat()]
                    ).encode()
                    await asyncio.to_thread(
                        self.cache.set, key, meta + b"\n" + response.content, ttl
                    )
                return response
            except UpstreamError as exc:
                status = str(exc.status_code or exc)
                span.set_status(trace.StatusCode.ERROR)
                raise
            finally:
                attrs = {
                    "tool": tool,
                    "upstream": upstream or host,
                    "status": status,
                    "cache_hit": hit,
                    "latency_ms": (self.clock() - started) * 1000,
                }
                for name, value in attrs.items():
                    if isinstance(value, (str, bool, float)):
                        span.set_attribute(name, value)
                log.info("upstream.get", extra={**attrs, "args_hash": digest})

    async def _fetch(self, request: httpx.Request, breaker: CircuitBreaker) -> httpx.Response:
        generation = breaker.admit()
        healthy = False
        token = _private_request.set(True)
        try:
            for attempt in range(3):
                if generation != breaker.generation:
                    raise CircuitOpenError("circuit_open")
                try:
                    response = await self.client.send(request, follow_redirects=False)
                except httpx.TimeoutException:
                    if attempt == 2 or breaker.probing:
                        raise UpstreamError("timeout") from None
                except httpx.RequestError:
                    raise UpstreamError("transport_error") from None
                else:
                    healthy = not response.is_server_error
                    if response.is_success:
                        return response
                    if healthy or attempt == 2 or breaker.probing:
                        raise UpstreamError("upstream_status", response.status_code)
                await asyncio.sleep(0.1 * 2**attempt)
            raise AssertionError("unreachable")
        finally:
            _private_request.reset(token)
            breaker.finish(generation, healthy)
