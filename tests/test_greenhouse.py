"""Tests for the Greenhouse board adapter."""

import httpx

from job_agent.adapters.greenhouse import GreenhouseSource, html_to_text

BOARD = {
    "jobs": [
        {
            "id": 1,
            "title": "Software Engineer",
            "absolute_url": "https://boards.greenhouse.io/stripe/jobs/1",
            "location": {"name": "Toronto, Canada"},
            "updated_at": "2026-12-10T10:00:00-05:00",
            "content": "&lt;p&gt;Build and ship APIs.&lt;/p&gt;",
            "company_name": "Stripe",
        },
        {
            "id": 2,
            "title": "Software Engineer",
            "absolute_url": "https://boards.greenhouse.io/stripe/jobs/2",
            "location": {"name": "San Francisco, CA"},
            "updated_at": "2026-12-10T10:00:00-05:00",
            "content": "",
        },
    ]
}


def make_source(handler: httpx.MockTransport) -> GreenhouseSource:
    """Build a source on one board with a fake HTTP client."""
    return GreenhouseSource(boards=("stripe",), client=httpx.Client(transport=handler))


def test_canadian_jobs_kept_with_clean_text() -> None:
    """Only the Toronto job is kept, and its HTML becomes plain text."""
    source = make_source(httpx.MockTransport(lambda _r: httpx.Response(200, json=BOARD)))

    postings = source.fetch("ignored")

    assert len(postings) == 1
    assert postings[0].company == "Stripe"
    assert postings[0].description == "Build and ship APIs."


def test_bad_board_is_skipped() -> None:
    """A board that 404s returns nothing instead of crashing the run."""
    source = make_source(httpx.MockTransport(lambda _r: httpx.Response(404)))

    assert source.fetch("ignored") == []


def test_html_to_text_squeezes_spaces() -> None:
    """Tags become spaces and runs of spaces collapse."""
    assert html_to_text("&lt;li&gt;Python&lt;/li&gt;&lt;li&gt;SQL&lt;/li&gt;") == "Python SQL"
