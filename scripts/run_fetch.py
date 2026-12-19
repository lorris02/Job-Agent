"""Fetch postings from every source and store the new ones."""

from job_agent.adapters.adzuna import AdzunaSource
from job_agent.adapters.base import JobSource
from job_agent.adapters.greenhouse import GreenhouseSource
from job_agent.adapters.jsearch import JSearchSource
from job_agent.config import Settings
from job_agent.db.engine import make_engine, make_session_factory
from job_agent.db.store import save_new

QUERY = "software developer"


def main() -> None:
    """Fetch one query from each source, save new postings and print the counts."""
    settings = Settings()
    sources: list[JobSource] = [
        AdzunaSource(
            settings.adzuna_app_id,
            settings.adzuna_app_key.get_secret_value(),
            max_pages=1,
        ),
        JSearchSource(settings.jsearch_api_key.get_secret_value()),
        GreenhouseSource(),
    ]
    session_factory = make_session_factory(make_engine(settings))
    for source in sources:
        postings = source.fetch(QUERY)
        with session_factory.begin() as session:
            saved = save_new(session, postings)
        print(f"{source.name}: fetched {len(postings)}, saved {saved}")


if __name__ == "__main__":
    main()
