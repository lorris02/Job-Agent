"""Fill in full descriptions for kept jobs that only have a short snippet."""

import logging

import httpx
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from job_agent.adapters.jsearch import JSearchSource
from job_agent.db.tables import Job, Score
from job_agent.dedup import make_key, same_job
from job_agent.models import JobPosting

THIN_CHARS = 1000
logger = logging.getLogger(__name__)


def find_full(job: Job, hits: list[JobPosting]) -> JobPosting | None:
    """Return the first hit that is the same job with a longer description."""
    key = make_key(job.company, job.title, job.location)
    for hit in hits:
        if len(hit.description) <= len(job.description):
            continue
        if same_job(key, make_key(hit.company, hit.title, hit.location)):
            return hit
    return None


def enrich_thin(session: Session, source: JSearchSource, limit: int) -> int:
    """Swap snippets for full descriptions and clear those jobs' old scores.

    Args:
        session: Open database session.
        source: JSearch source used for the lookups.
        limit: Most jobs to look up, which is also the most API calls.

    Returns:
        How many jobs got a full description.
    """
    stmt = (
        select(Job)
        .where(Job.filter_status == "kept", func.length(Job.description) < THIN_CHARS)
        .order_by(Job.id)
        .limit(limit)
    )
    enriched = 0
    for job in session.scalars(stmt).all():
        try:
            hits = source.lookup(job.title, job.company)
        except httpx.HTTPError:
            logger.exception("lookup failed for job %s", job.id)
            continue
        hit = find_full(job, hits)
        if hit is None:
            logger.info(
                "no full match for job %s: %s hits %s",
                job.id,
                len(hits),
                [f"{hit.company} | {hit.title}" for hit in hits[:5]],
            )
            continue
        job.description = hit.description
        session.execute(delete(Score).where(Score.job_id == job.id))
        enriched += 1
    return enriched
