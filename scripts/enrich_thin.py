"""Fill in full descriptions for thin kept jobs from JSearch."""

import argparse
import logging

from job_agent.adapters.jsearch import JSearchSource
from job_agent.config import Settings
from job_agent.db.engine import make_engine, make_session_factory
from job_agent.enrich import enrich_thin


def main() -> None:
    """Look up thin jobs and save any full descriptions found."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=3, help="most JSearch calls to make")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)

    settings = Settings()
    source = source = JSearchSource(settings.jsearch_api_key.get_secret_value())
    session_factory = make_session_factory(make_engine(settings))
    with session_factory.begin() as session:
        enriched = enrich_thin(session, source, args.limit)
    print(f"filled in {enriched} of up to {args.limit} jobs")


if __name__ == "__main__":
    main()
