"""Tests for the scorer, using a fake client instead of the real API."""

from decimal import Decimal
from types import SimpleNamespace
from typing import Any, cast

import anthropic
import pytest
from anthropic.types import Usage
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from job_agent.db.tables import Job, Score
from job_agent.models import FitScore
from job_agent.scoring import call_cost, job_text, score_job, score_unscored

FIT = FitScore(
    score=80,
    summary="Strong Python and FastAPI match.",
    matched_skills=["Python", "FastAPI"],
    missing_skills=["Kubernetes"],
    enough_detail=True,
)


class FakeMessages:
    """Stands in for client.messages and records each call."""

    def __init__(self, parsed: FitScore | None) -> None:
        """Store the answer the fake should return."""
        self.parsed = parsed
        self.calls: list[dict[str, Any]] = []

    def parse(self, **kwargs: Any) -> SimpleNamespace:
        """Return a canned response shaped like the real one."""
        self.calls.append(kwargs)
        return SimpleNamespace(
            parsed_output=self.parsed,
            stop_reason="end_turn",
            usage=Usage(input_tokens=1000, output_tokens=200),
        )


def fake_client(parsed: FitScore | None) -> tuple[anthropic.Anthropic, FakeMessages]:
    """Build a fake client and return it with its messages stand-in."""
    messages = FakeMessages(parsed)
    client = SimpleNamespace(messages=messages)
    return cast(anthropic.Anthropic, client), messages


def make_job() -> Job:
    """Build an unsaved job with fixed test values."""
    return Job(
        id=1,
        title="Junior Developer",
        company="Acme",
        location="Toronto, ON",
        description="Python and FastAPI.",
    )


def test_score_job_returns_score_and_cost() -> None:
    """A good answer comes back with its cost."""
    client, _ = fake_client(FIT)

    fit, cost = score_job(client, "my resume", make_job())

    assert fit == FIT
    assert cost == Decimal("0.0002")


def test_resume_is_cached_and_posting_is_tagged() -> None:
    """The resume block is cached and the posting is wrapped in tags."""
    client, messages = fake_client(FIT)

    score_job(client, "my resume", make_job())

    call = messages.calls[0]
    assert call["system"][1]["cache_control"] == {"type": "ephemeral"}
    assert "my resume" in call["system"][1]["text"]
    assert call["messages"][0]["content"].startswith("<posting>")


def test_no_answer_raises() -> None:
    """A missing answer raises instead of saving a fake score."""
    client, _ = fake_client(None)

    with pytest.raises(ValueError, match="no score for job 1"):
        score_job(client, "my resume", make_job())


def test_cache_reads_cost_less() -> None:
    """Cached tokens are billed at a tenth of the input price."""
    fresh = call_cost(Usage(input_tokens=1000, output_tokens=0))
    cached = call_cost(Usage(input_tokens=0, output_tokens=0, cache_read_input_tokens=1000))

    assert cached == fresh / 10


def test_job_text_handles_missing_location() -> None:
    """A job with no location says so instead of printing None."""
    job = make_job()
    job.location = None

    assert "Location: not given" in job_text(job)


def save_jobs(session: Session, count: int) -> None:
    """Save kept jobs to score."""
    for n in range(count):
        session.add(
            Job(
                title=f"Developer {n}",
                company="Acme",
                location="Toronto, ON",
                description="Python.",
                filter_status="kept",
            )
        )
    session.flush()


def score_count(session: Session) -> int:
    """Return how many scores are saved."""
    return session.scalar(select(func.count()).select_from(Score)) or 0


def test_scores_all_unscored_jobs(session: Session) -> None:
    """Every kept job gets one saved score."""
    save_jobs(session, 3)
    client, _ = fake_client(FIT)

    assert score_unscored(session, client, "my resume") == 3
    assert score_count(session) == 3


def test_scored_jobs_are_skipped(session: Session) -> None:
    """A second run pays for nothing new."""
    save_jobs(session, 2)
    client, messages = fake_client(FIT)
    score_unscored(session, client, "my resume")
    session.flush()

    assert score_unscored(session, client, "my resume") == 0
    assert len(messages.calls) == 2


def test_stops_at_cap(session: Session) -> None:
    """Scoring stops once the day's spend reaches the cap."""
    save_jobs(session, 3)
    client, _ = fake_client(FIT)

    scored = score_unscored(session, client, "my resume", cap=Decimal("0.0003"))

    assert scored == 2
