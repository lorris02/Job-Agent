"""Tests for saving postings and the seen memory."""

from datetime import UTC, datetime

from pydantic import HttpUrl
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from job_agent.db.store import is_seen, save_new
from job_agent.db.tables import Job, Listing
from job_agent.models import JobPosting


def make_posting(
    source_id: str = "1", source: str = "adzuna", title: str = "Junior Developer"
) -> JobPosting:
    """Build a posting with fixed test values."""
    return JobPosting(
        source=source,
        source_id=source_id,
        title=title,
        company="Acme",
        location="Toronto, ON",
        remote=False,
        description="Build things.",
        url=HttpUrl("https://example.com/jobs/1"),
        posted_at=datetime(2026, 12, 17, tzinfo=UTC),
    )


def count(session: Session, table: type[Job] | type[Listing]) -> int:
    """Return how many rows a table has."""
    return session.scalar(select(func.count()).select_from(table)) or 0


def test_saves_new_postings(session: Session) -> None:
    """Each new posting becomes one job and one listing."""
    saved = save_new(session, [make_posting("1"), make_posting("2", title="Data Analyst")])

    assert saved == 2
    assert count(session, Job) == 2
    assert count(session, Listing) == 2


def test_second_save_skips_seen(session: Session) -> None:
    """Saving the same postings again stores nothing new."""
    save_new(session, [make_posting("1"), make_posting("2", title="Data Analyst")])

    saved = save_new(session, [make_posting("1"), make_posting("2")])

    assert saved == 0
    assert count(session, Job) == 2


def test_duplicate_in_one_batch_saved_once(session: Session) -> None:
    """The same posting twice in one response is only stored once."""
    saved = save_new(session, [make_posting("1"), make_posting("1")])

    assert saved == 1


def test_same_id_on_different_sources_both_saved(session: Session) -> None:
    """IDs only count as seen within their own source."""
    saved = save_new(
        session, [make_posting("1", source="adzuna"), make_posting("1", source="jsearch")]
    )

    assert saved == 1
    assert count(session, Listing) == 2


def test_is_seen_after_save(session: Session) -> None:
    """A posting is not seen before it's saved, and is seen after."""
    posting = make_posting("1")

    assert not is_seen(session, posting)
    save_new(session, [posting])
    assert is_seen(session, posting)


def test_dropped_posting_saved_with_rule(session: Session) -> None:
    """A posting that fails a filter is saved as dropped with its rule."""
    posting = make_posting().model_copy(update={"title": "Senior Developer"})
    save_new(session, [posting])
    job = session.scalars(select(Job)).one()
    assert job.filter_status == "dropped"
    assert job.drop_rule == "seniority"


def test_kept_posting_has_no_rule(session: Session) -> None:
    """A posting that passes every filter is saved as kept."""
    posting = make_posting().model_copy(
        update={"title": "Junior Developer", "description": "Python and SQL."}
    )
    save_new(session, [posting])
    job = session.scalars(select(Job)).one()
    assert job.filter_status == "kept"
    assert job.drop_rule is None


def test_duplicate_from_other_source_joins_job(session: Session) -> None:
    """Saves the same job from two sources as one job with two listings."""
    first = make_posting()
    second = make_posting().model_copy(update={"source": "jsearch", "source_id": "j-1"})

    assert save_new(session, [first, second]) == 1
    job = session.scalars(select(Job)).one()
    assert len(job.listings) == 2


def test_duplicate_in_later_run_joins_job(session: Session) -> None:
    """Attaches a duplicate from a later fetch to the saved job."""
    save_new(session, [make_posting()])
    later = make_posting().model_copy(update={"source": "jsearch", "source_id": "j-1"})

    assert save_new(session, [later]) == 0
    job = session.scalars(select(Job)).one()
    assert len(job.listings) == 2


def test_different_jobs_saved_apart(session: Session) -> None:
    """Keeps two different jobs as two jobs."""
    first = make_posting()
    second = make_posting().model_copy(update={"source_id": "other-1", "title": "Data Analyst"})

    assert save_new(session, [first, second]) == 2
