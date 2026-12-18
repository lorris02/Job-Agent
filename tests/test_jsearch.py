"""Tests for the JSearch source adapter."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx

from job_agent.adapters.jsearch import JSearchSource

FIXTURE = Path(__file__).parent / "fixtures" / "jsearch_search.json"


def load_fixture() -> dict[str, Any]:
    """Load the saved JSearch v2 response."""
    data: dict[str, Any] = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return data


def make_source(handler: Callable[[httpx.Request], httpx.Response]) -> JSearchSource:
    """Build a JSearchSource whose HTTP calls go to the given handler."""
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return JSearchSource(api_key="test-key", client=client)


def test_fetch_maps_jobs_to_postings() -> None:
    """Each job in the response becomes a JobPosting with the right fields."""
    fixture = load_fixture()
    first = fixture["data"]["jobs"][0]
    source = make_source(lambda _request: httpx.Response(200, json=fixture))

    postings = source.fetch("software developer")

    assert len(postings) == len(fixture["data"]["jobs"])
    assert postings[0].source == "jsearch"
    assert postings[0].source_id == first["job_uid"]
    assert postings[0].title == first["job_title"]
    assert postings[0].company == first["employer_name"]
    assert postings[0].remote == first["job_is_remote"]


def test_fetch_sends_query_and_headers() -> None:
    """The request carries the location in the query, Canada, the date filter and both headers."""
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"data": {"jobs": [], "cursor": ""}})

    make_source(handler).fetch("software developer")

    request = seen[0]
    assert request.url.path == "/search-v2"
    assert request.url.params["query"] == "software developer in Ontario"
    assert request.url.params["country"] == "ca"
    assert request.url.params["date_posted"] == "today"
    assert request.headers["X-RapidAPI-Key"] == "test-key"
    assert request.headers["X-RapidAPI-Host"] == "jsearch.p.rapidapi.com"


def test_missing_employer_and_date() -> None:
    """A job with no employer gets "Unknown" and no posted date gives None."""
    fixture = load_fixture()
    job = {
        **fixture["data"]["jobs"][0],
        "employer_name": None,
        "job_posted_at_datetime_utc": None,
    }
    body = {"data": {"jobs": [job], "cursor": ""}}
    source = make_source(lambda _request: httpx.Response(200, json=body))

    postings = source.fetch("data analyst")

    assert postings[0].company == "Unknown"
    assert postings[0].posted_at is None
