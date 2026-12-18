"""Save job postings, skipping any already seen."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from job_agent.db.tables import Job, Listing
from job_agent.filters.rules import drop_reason
from job_agent.models import JobPosting


def is_seen(session: Session, posting: JobPosting) -> bool:
    """Return True if this source has already listed this posting."""
    stmt = select(Listing.id).where(
        Listing.source == posting.source,
        Listing.source_id == posting.source_id,
    )
    return session.scalar(stmt) is not None


def save_new(session: Session, postings: list[JobPosting]) -> int:
    """Add the postings not seen before to the session and return how many were new."""
    saved = 0
    batch_keys: set[tuple[str, str]] = set()
    for posting in postings:
        key = (posting.source, posting.source_id)
        if key in batch_keys or is_seen(session, posting):
            continue
        batch_keys.add(key)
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
        job.listings.append(
            Listing(source=posting.source, source_id=posting.source_id, url=str(posting.url))
        )
        session.add(job)
        saved += 1
    return saved
