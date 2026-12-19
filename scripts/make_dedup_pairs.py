"""Export the closest-looking job pairs to a CSV for hand labelling."""

import csv
from itertools import combinations
from pathlib import Path

from rapidfuzz import fuzz
from sqlalchemy import select

from job_agent.config import Settings
from job_agent.db.engine import make_engine, make_session_factory
from job_agent.db.tables import Job
from job_agent.dedup import make_key

OUT_PATH = Path("evals/dedup_pairs.csv")
PAIR_COUNT = 40
COMPANY_FLOOR = 70
HEADER = [
    "a_company",
    "a_title",
    "a_location",
    "b_company",
    "b_title",
    "b_location",
    "label",
]


def main() -> None:
    """Write the closest job pairs with an empty label column."""
    session_factory = make_session_factory(make_engine(Settings()))
    with session_factory() as session:
        jobs = session.scalars(select(Job)).all()
        keyed = [(job, make_key(job.company, job.title, job.location)) for job in jobs]
        scored: list[tuple[float, Job, Job]] = []
        for (job_a, key_a), (job_b, key_b) in combinations(keyed, 2):
            company = fuzz.ratio(key_a.company, key_b.company)
            if company < COMPANY_FLOOR:
                continue
            title = fuzz.token_sort_ratio(key_a.title, key_b.title)
            scored.append((company + title, job_a, job_b))
        scored.sort(key=lambda item: item[0], reverse=True)

        OUT_PATH.parent.mkdir(exist_ok=True)
        with OUT_PATH.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(HEADER)
            for _, job_a, job_b in scored[:PAIR_COUNT]:
                writer.writerow(
                    [
                        job_a.company,
                        job_a.title,
                        job_a.location,
                        job_b.company,
                        job_b.title,
                        job_b.location,
                        "",
                    ]
                )
    print(f"found {len(scored)} candidate pairs, wrote {min(len(scored), PAIR_COUNT)}")


if __name__ == "__main__":
    main()
