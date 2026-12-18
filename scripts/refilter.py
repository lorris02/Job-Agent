"""Re-check saved jobs against the current filter rules."""

from pydantic import HttpUrl
from sqlalchemy import select

from job_agent.config import Settings
from job_agent.db.engine import make_engine, make_session_factory
from job_agent.db.tables import Job
from job_agent.filters.rules import drop_reason
from job_agent.models import JobPosting


def to_posting(job: Job) -> JobPosting:
    """Rebuild a posting from a saved job and its first listing."""
    listing = job.listings[0]
    return JobPosting(
        source=listing.source,
        source_id=listing.source_id,
        title=job.title,
        company=job.company,
        location=job.location,
        remote=job.remote,
        description=job.description,
        url=HttpUrl(listing.url),
        posted_at=job.posted_at,
    )


def main() -> None:
    """Set filter_status and drop_rule on every saved job."""
    session_factory = make_session_factory(make_engine(Settings()))
    dropped = 0
    with session_factory.begin() as session:
        jobs = session.scalars(select(Job)).all()
        for job in jobs:
            reason = drop_reason(to_posting(job))
            job.filter_status = "dropped" if reason else "kept"
            job.drop_rule = reason
            if reason:
                dropped += 1
        print(f"checked {len(jobs)}, dropped {dropped}")


if __name__ == "__main__":
    main()
