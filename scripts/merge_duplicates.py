"""Merge duplicate jobs saved before dedup ran in the store."""

import argparse

from sqlalchemy import delete, select

from job_agent.config import Settings
from job_agent.db.engine import make_engine, make_session_factory
from job_agent.db.store import find_match
from job_agent.db.tables import Job, Score
from job_agent.dedup import JobKey, make_key


def main() -> None:
    """Move each duplicate's listings onto the oldest matching job, then delete it."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="save the changes")
    args = parser.parse_args()

    session_factory = make_session_factory(make_engine(Settings()))
    with session_factory() as session:
        keepers: list[tuple[JobKey, Job]] = []
        merged = 0
        jobs = session.scalars(select(Job).order_by(Job.id)).all()
        for job in jobs:
            key = make_key(job.company, job.title, job.location)
            keeper = find_match(keepers, key)
            if keeper is None:
                keepers.append((key, job))
                continue
            print(f"merge {job.id} into {keeper.id}: {job.company} | {job.title}")
            session.execute(delete(Score).where(Score.job_id.in_([job.id, keeper.id])))
            for listing in list(job.listings):
                listing.job = keeper
                if len(job.description or "") > len(keeper.description or ""):
                    keeper.description = job.description
            session.delete(job)
            merged += 1

        if args.apply:
            session.commit()
            print(f"merged {merged} jobs")

        else:
            print(f"dry run: would merge {merged} jobs, add --apply to save")


if __name__ == "__main__":
    main()
