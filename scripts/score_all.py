"""Score every unscored kept job, then print all scores high to low."""

import argparse
import logging
from pathlib import Path

import anthropic
from sqlalchemy import delete, select

from job_agent.config import Settings
from job_agent.db.engine import make_engine, make_session_factory
from job_agent.db.tables import Job, Score
from job_agent.scoring import DAILY_CAP, score_unscored, spent_today

RESUME_PATH = Path("data/resume.md")

parser = argparse.ArgumentParser()
parser.add_argument(
    "--rescore", action="store_true", help="clear kept jobs' scores and score them again"
)
args = parser.parse_args()


def main() -> None:
    """Score, save, and print a ranked list."""
    logging.basicConfig(level=logging.INFO)
    settings = Settings()
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key.get_secret_value())
    resume = RESUME_PATH.read_text(encoding="utf-8")

    session_factory = make_session_factory(make_engine(settings))
    with session_factory.begin() as session:
        cap = DAILY_CAP
        if args.rescore:
            cap -= spent_today(session)
            kept_ids = select(Job.id).where(Job.filter_status == "kept")
            session.execute(
                delete(Score)
                .where(Score.job_id.in_(kept_ids))
                .execution_options(synchronize_session=False)
            )
        scored = score_unscored(session, client, resume, cap)
        print(f"scored {scored} jobs, spent ${spent_today(session):.4f} today\n")

        rows = session.execute(
            select(Score.score, Score.enough_detail, Job.title, Job.company)
            .join(Job, Job.id == Score.job_id)
            .where(Job.filter_status == "kept")
            .order_by(Score.score.desc())
        ).all()
        for score, enough_detail, title, company in rows:
            flag = "" if enough_detail else "  (thin posting)"
            print(f"{score:>3}  {title} at {company}{flag}")


if __name__ == "__main__":
    main()
