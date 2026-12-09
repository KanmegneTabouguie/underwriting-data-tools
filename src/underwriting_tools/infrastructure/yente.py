"""Local yente adapter. Never follow redirects or use environment proxies."""

import os
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, Field

from underwriting_tools.domain.errors import UpstreamError
from underwriting_tools.domain.screening import Hit, ScreenInput


class FeatureEvidence(BaseModel):
    score: float
    query: str | None = None


class Candidate(BaseModel):
    model_config = ConfigDict(strict=True)
    caption: str
    entity_schema: str = Field(alias="schema")
    score: float = Field(ge=0, le=1)
    explanations: dict[str, FeatureEvidence] = Field(default_factory=dict)
    properties: dict[str, list[str]]
    datasets: list[str] = Field(min_length=1)


class YenteAdapter:
    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        endpoints = {"host": "http://127.0.0.1:8000", "compose": "http://yente:8000"}
        base_url = endpoints.get(os.getenv("YENTE_LOCATION", "host"))
        if base_url is None:
            raise UpstreamError("invalid local screening configuration")
        async with httpx.AsyncClient(
            base_url=base_url, trust_env=False, follow_redirects=False, timeout=5
        ) as client:
            response = await client.request(method, path, **kwargs)
            response.raise_for_status()
            return response.json()

    async def dataset_version(self) -> str:
        try:
            catalog = await self._request("GET", "/catalog")
            for dataset in catalog["datasets"]:
                if dataset["name"] == "default":
                    version = dataset["index_version"]
                    if dataset["index_current"] is True and isinstance(version, str) and version:
                        return version
                    break
        except (httpx.HTTPError, KeyError, TypeError, ValueError):
            pass
        raise UpstreamError("screening index unavailable or outdated")

    async def match(self, subject: ScreenInput) -> list[Hit]:
        properties = {"name": [subject.name]}
        if subject.birth_date:
            properties["birthDate"] = [subject.birth_date.isoformat()]
        if subject.country:
            properties["country"] = [subject.country.lower()]
        query = {
            "schema": "Person" if subject.entity_type == "person" else "Company",
            "properties": properties,
        }
        try:
            payload = await self._request(
                "POST",
                "/match/default",
                params={"threshold": subject.threshold, "cutoff": 0},
                json={"queries": {"subject": query}},
            )
            batch = payload["responses"]["subject"]
            if batch["status"] != 200 or not isinstance(batch["results"], list):
                raise ValueError("incomplete match response")
            hits = []
            for row in batch["results"]:
                candidate = Candidate.model_validate(row)
                if candidate.score < subject.threshold:
                    continue
                explained = {
                    feature.query.casefold()
                    for feature in candidate.explanations.values()
                    if feature.query and feature.score > 0
                }
                matched = []
                for field, (value,) in properties.items():
                    values = candidate.properties.get(field, [])
                    if field == "name":
                        values = [
                            *values,
                            *candidate.properties.get("alias", []),
                            candidate.caption,
                        ]
                    if value.casefold() in explained or any(
                        value.casefold() == item.casefold() for item in values
                    ):
                        matched.append(field)
                hits.append(
                    Hit(
                        caption=candidate.caption,
                        schema=candidate.entity_schema,
                        match_score=candidate.score,
                        topics=candidate.properties.get("topics", []),
                        datasets=candidate.datasets,
                        matched_fields=matched,
                    )
                )
            total = batch["total"]["value"]
            if type(total) is not int or total < 0 or (total > 0 and not hits):
                raise ValueError("missing matched candidates")
            return hits
        except (httpx.HTTPError, KeyError, TypeError, ValueError):
            raise UpstreamError("local screening request failed") from None
