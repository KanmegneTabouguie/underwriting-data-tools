"""Recherche d'entreprises adapter for legal entities and their establishments."""

import re
from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field

from underwriting_tools.application.ports import HttpPort
from underwriting_tools.domain.company import CompanyResult
from underwriting_tools.domain.errors import ToolError, UpstreamError

SEARCH_URL = "https://recherche-entreprises.api.gouv.fr/search"


class Establishment(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True)
    siret: str | None = Field(default=None, pattern=r"^[0-9]{14}$")
    adresse: str | None = None


class LegalEntity(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True)
    siren: str = Field(pattern=r"^[0-9]{9}$")
    nom_raison_sociale: str | None = None
    nom_complet: str | None = None
    etat_administratif: str
    activite_principale: str | None = None
    siege: Establishment | None = None
    matching_etablissements: list[Establishment] = Field(default_factory=list)


async def search_company(query: str, http: HttpPort) -> CompanyResult | ToolError:
    compact = "".join(query.split())
    identifier = compact if re.fullmatch(r"[0-9]{9}(?:[0-9]{5})?", compact) else None
    is_siret = identifier is not None and len(identifier) == 14
    params = {
        "q": identifier or query,
        "per_page": "1",
        "minimal": "true",
        "include": "siege,matching_etablissements" if is_siret else "siege",
    }
    try:
        response = await http.get(
            SEARCH_URL,
            params,
            tool="lookup_company",
            upstream="recherche-entreprises",
            cache_namespace="company",
            ttl=300,
        )
    except UpstreamError as exc:
        return ToolError(str(exc), "upstream_error")

    no_match = ToolError("no match for company", "not_found")
    try:
        rows = response.json()["results"]
        if not isinstance(rows, list):
            raise ValueError("invalid results")
        if not rows:
            return no_match
        entity = LegalEntity.model_validate(rows[0])
        if identifier and entity.siren != identifier[:9]:
            return no_match
        site = entity.siege or Establishment()
        if is_siret and site.siret != identifier:
            match = next((e for e in entity.matching_etablissements if e.siret == identifier), None)
            if match is None:
                return no_match
            site = match
        if site.siret and not site.siret.startswith(entity.siren):
            raise ValueError("inconsistent establishment")
        state = entity.etat_administratif.upper()
        if state not in {"A", "C"}:
            raise ValueError("unknown company status")
        naf = (entity.activite_principale or "").upper()
        return CompanyResult(
            denomination=entity.nom_raison_sociale or entity.nom_complet or "",
            siren=entity.siren,
            siret=site.siret,
            address=site.adresse or None,
            naf=naf if re.fullmatch(r"[0-9]{2}\.[0-9]{2}[A-Z]", naf) else None,
            status="active" if state == "A" else "ceased",
            fetched_at=response.extensions.get("fetched_at", datetime.now(UTC)),
        )
    except (ValueError, KeyError, TypeError):
        return ToolError("invalid company registry response", "upstream_error")
