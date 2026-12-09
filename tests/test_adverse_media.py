from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from underwriting_tools.domain.adverse_media import Article, evaluate_articles

NOW = datetime(2026, 12, 8, tzinfo=UTC)


def article(host, tone, days=0):
    return Article(
        title="Fixture headline",
        url=f"https://{host}/news",
        domain=host,
        published=NOW - timedelta(days=days),
        tone=tone,
    )


def test_one_recent_qualifying_article_per_publisher():
    old = article("www.example.org", -7, 2)
    recent = article("EXAMPLE.ORG", -6)
    other = article("another.example", -8, 1)
    result = evaluate_articles([old, other, recent, article("neutral.example", 0)], NOW)
    assert result.signal == "review"
    assert result.articles == [recent, other]


@pytest.mark.parametrize("articles", [[], [article("example.org", -5)]])
def test_no_qualifying_coverage(articles):
    result = evaluate_articles(articles, NOW)
    assert result.signal == "none" and result.articles == []


def test_source_and_score_must_be_valid():
    fields = article("example.org", -6).model_dump()
    for change in (
        {"domain": "different.example"},
        {"tone": float("nan")},
        {"url": "file:///tmp/news"},
    ):
        with pytest.raises(ValidationError):
            Article.model_validate(fields | change)
