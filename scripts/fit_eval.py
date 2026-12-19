"""Score the hand-labelled fit cases live and report how often the bands agree."""

import csv
from decimal import Decimal
from pathlib import Path
from statistics import median

import anthropic
from sqlalchemy import select

from job_agent.config import Settings
from job_agent.db.engine import make_engine, make_session_factory
from job_agent.db.tables import Job
from job_agent.scoring import score_job

CASES_PATH = Path("evals/fit_cases.csv")
RESUME_PATH = Path("data/resume.md")
RUNS = 3


def band(score: int) -> str:
    """Turn a 0-100 score into the dashboard band."""
    if score >= 70:
        return "strong"
    if score >= 45:
        return "maybe"
    return "weak"


def main() -> None:
    """Score each case with the current prompt and print the mismatches."""
    settings = Settings()
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key.get_secret_value())
    resume = RESUME_PATH.read_text(encoding="utf-8")
    with CASES_PATH.open(encoding="utf-8", newline="") as file:
        cases = list(csv.DictReader(file))

    agree = 0
    total = Decimal(0)
    session_factory = make_session_factory(make_engine(settings))
    with session_factory() as session:
        for case in cases:
            stmt = select(Job).where(Job.company == case["company"], Job.title == case["title"])
            job = session.scalars(stmt).first()
            if job is None:
                print(f"missing: {case['company']} | {case['title']}")
                continue
            scores = []
            for _ in range(RUNS):
                fit, cost = score_job(client, resume, job)
                total += cost
                scores.append(fit.score)
            score = int(median(scores))
            got = band(score)
            if got == case["expected"]:
                agree += 1
            else:
                print(f"{score:>3} {got:<6} want {case['expected']:<6} {scores} {case['title']}")
                print(f"    missing: {', '.join(fit.missing_skills)}")
    print(f"\nagree {agree}/{len(cases)} ({agree / len(cases):.0%}), cost ${total:.4f}")


if __name__ == "__main__":
    main()
