"""Errors safe to surface to tool adapters."""

from dataclasses import dataclass
from typing import Literal


class UpstreamError(Exception):
    def __init__(self, reason: str, status_code: int | None = None) -> None:
        super().__init__(reason)
        self.status_code = status_code


class CircuitOpenError(UpstreamError):
    pass


@dataclass(frozen=True)
class ToolError:
    message: str
    code: Literal["invalid_input", "not_found", "upstream_error", "screening_disabled"]
