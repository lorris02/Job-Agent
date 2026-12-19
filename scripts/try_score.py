"""Score one kept job with the real API and print the result."""

import argparse
from pathlib import Path

import anthropic
from sqlalchemy import func, select

from job_agent.config import Settings
from job_agent.db.engine import make_engine, make_session_factory
from job_agent.db.tables import Job
from job_agent.scoring import score_job

RESUME_PATH = Path("data/resume.md")


def main() -> None:
    """Score the job given by --job-id, or the first kept job."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job-id", type=int, help="job to score")
    args = parser.parse_args()

    settings = Settings()
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key.get_secret_value())
    resume = RESUME_PATH.read_text(encoding="utf-8")

    session_factory = make_session_factory(make_engine(settings))
    with session_factory() as session:
        stmt = (
            select(Job)
            .where(Job.filter_status == "kept")
            .order_by(func.length(Job.description).desc())
        )
        if args.job_id is not None:
            stmt = select(Job).where(Job.id == args.job_id)
        job = session.scalars(stmt).first()
        if job is None:
            print("no job found")
            return

        fit, cost = score_job(client, resume, job)
        print(f"{job.id}: {job.title} at {job.company}")
        print(f"score {fit.score}: {fit.summary}")
        print(f"matched: {', '.join(fit.matched_skills)}")
        print(f"missing: {', '.join(fit.missing_skills)}")
        print(f"cost ${cost:.5f}")


if __name__ == "__main__":
    main()
