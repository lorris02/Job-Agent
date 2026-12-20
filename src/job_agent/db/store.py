"""Save job postings, skipping any already seen and merging duplicates."""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from job_agent.db.tables import Job, Listing, Score
from job_agent.dedup import JobKey, make_key, same_job
from job_agent.filters.rules import drop_reason
from job_agent.models import JobPosting


def is_seen(session: Session, posting: JobPosting) -> bool:
    """Return True if this source has already listed this posting."""
    stmt = select(Listing.id).where(
        Listing.source == posting.source,
        Listing.source_id == posting.source_id,
    )
    return session.scalar(stmt) is not None


def listed_job(session: Session, posting: JobPosting) -> Job | None:
    """Return the job this source already listed this posting under, if any."""
    stmt = (
        select(Job)
        .join(Job.listings)
        .where(Listing.source == posting.source, Listing.source_id == posting.source_id)
    )
    return session.scalar(stmt)


def upgrade_description(session: Session, job: Job, posting: JobPosting) -> None:
    """Keep the longer description and clear the job's score so it gets rescored."""
    if len(posting.description or "") <= len(job.description or ""):
        return
    job.description = posting.description
    if job.id is not None:
        session.execute(delete(Score).where(Score.job_id == job.id))


def find_match(candidates: list[tuple[JobKey, Job]], key: JobKey) -> Job | None:
    """Return the first saved job that is the same job as this key, if any."""
    for other_key, job in candidates:
        if same_job(key, other_key):
            return job
    return None


def save_new(session: Session, postings: list[JobPosting]) -> int:
    """Add the postings not seen before and return how many new jobs were made.

    A posting that matches a saved job is added to that job as another listing.
    """
    candidates = [
        (make_key(job.company, job.title, job.location), job)
        for job in session.scalars(select(Job))
    ]
    saved = 0
    batch_keys: set[tuple[str, str]] = set()
    for posting in postings:
        key = (posting.source, posting.source_id)
        if key in batch_keys:
            continue
        seen = listed_job(session, posting)
        if seen is not None:
            upgrade_description(session, seen, posting)
            continue
        batch_keys.add(key)
        listing = Listing(source=posting.source, source_id=posting.source_id, url=str(posting.url))
        job_key = make_key(posting.company, posting.title, posting.location)
        match = find_match(candidates, job_key)
        if match is not None:
            upgrade_description(session, match, posting)
            match.listings.append(listing)
            continue
        reason = drop_reason(posting)
        job = Job(
            title=posting.title,
            company=posting.company,
            location=posting.location,
            remote=posting.remote,
            description=posting.description,
            posted_at=posting.posted_at,
            filter_status="dropped" if reason else "kept",
            drop_rule=reason,
        )
        job.listings.append(listing)
        session.add(job)
        candidates.append((job_key, job))
        saved += 1
    return saved
