from pydantic import ValidationError

from underwriting_tools.application.ports import HttpPort
from underwriting_tools.domain.errors import ToolError
from underwriting_tools.domain.lei import LeiInput, LeiResult
from underwriting_tools.infrastructure.gleif import resolve_lei


async def lookup_lei(q: str, *, http: HttpPort) -> LeiResult | ToolError:
    try:
        query = LeiInput(q=q)
    except ValidationError:
        return ToolError("invalid LEI or company name", "invalid_input")
    return await resolve_lei(query.q, http)
