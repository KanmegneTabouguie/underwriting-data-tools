"""Evaluate scored news articles for human review."""

from datetime import datetime
from typing import Literal
from urllib.parse import urlsplit

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

TONE_THRESHOLD = -5.0


class AdverseMediaInput(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=250)
    months: int | None = Field(default=None, gt=0)


class Article(BaseModel):
    model_config = ConfigDict(
        strict=True, frozen=True, str_strip_whitespace=True, allow_inf_nan=False
    )
    title: str = Field(min_length=1)
    url: str
    published: AwareDatetime
    tone: float = Field(ge=-100, le=100)
    domain: str

    @model_validator(mode="after")
    def check_source(self) -> "Article":
        url = urlsplit(self.url)
        if url.scheme not in {"https", "http"} or not url.hostname or url.username is not None:
            raise ValueError("invalid publisher URL")
        if _domain(self.domain) != _domain(url.hostname):
            raise ValueError("publisher domain differs from URL")
        return self


def _domain(host: str) -> str:
    return host.lower().rstrip(".").removeprefix("www.")


class AdverseMediaResult(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True)
    signal: Literal["none", "review"]
    articles: list[Article]
    source: Literal["GDELT"] = "GDELT"
    fetched_at: AwareDatetime


def evaluate_articles(articles: list[Article], fetched_at: datetime) -> AdverseMediaResult:
    """Keep the most recent qualifying article per publisher host."""
    publishers: dict[str, Article] = {}
    for article in sorted(articles, key=lambda a: a.published, reverse=True):
        if article.tone < TONE_THRESHOLD:
            publishers.setdefault(_domain(article.domain), article)
    return AdverseMediaResult(
        signal="review" if publishers else "none",
        articles=list(publishers.values()),
        fetched_at=fetched_at,
    )
