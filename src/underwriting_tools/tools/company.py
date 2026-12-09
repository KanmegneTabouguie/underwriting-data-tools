from pydantic import ValidationError

from underwriting_tools.application.ports import HttpPort
from underwriting_tools.domain.company import CompanyLookupInput, CompanyResult
from underwriting_tools.domain.errors import ToolError
from underwriting_tools.infrastructure.recherche_entreprises import search_company


async def lookup_company(q: str, *, http: HttpPort) -> CompanyResult | ToolError:
    try:
        query = CompanyLookupInput(q=q).q
    except ValidationError:
        return ToolError("invalid company query", "invalid_input")
    return await search_company(query, http)
