from datetime import datetime
from typing import Any

import httpx

from job_agent.http_client import get_with_retry, make_client
from job_agent.models import JobPosting

JSEARCH_URL = "https://jsearch.p.rapidapi.com/search-v2"
JSEARCH_HOST = "jsearch.p.rapidapi.com"


class JSearchSource:
    """Fetches recent Canadian postings from the JSearch API on RapidAPI."""

    name: str = "jsearch"

    def __init__(
        self,
        api_key: str,
        location: str = "Ontario",
        date_posted: str = "today",
        client: httpx.Client | None = None,
    ) -> None:
        """Set up the source.

        Args:
            api_key: RapidAPI key subscribed to JSearch.
            location: Place added to every query, like "software developer in Ontario".
            date_posted: How recent postings must be ("today", "3days", "week").
            client: HTTP client to use, so tests can pass a fake one.
        """
        self._api_key = api_key
        self._location = location
        self._date_posted = date_posted
        self._client = client or make_client()

    def fetch(self, query: str) -> list[JobPosting]:
        """Return one page of postings for a query, to stay inside the free plan's limit."""
        return self._search(f"{query} in {self._location}", self._date_posted)

    def lookup(self, title: str, company: str) -> list[JobPosting]:
        """Search for one known job by its title and company, from the last month."""
        return self._search(f"{title} {company}", "month")

    def _search(self, query: str, date_posted: str) -> list[JobPosting]:
        response = get_with_retry(
            self._client,
            JSEARCH_URL,
            params={"query": query, "country": "ca", "date_posted": date_posted},
            headers={"X-RapidAPI-Key": self._api_key, "X-RapidAPI-Host": JSEARCH_HOST},
        )
        jobs: list[dict[str, Any]] = response.json()["data"]["jobs"]
        return [self._to_posting(job) for job in jobs]

    def _to_posting(self, job: dict[str, Any]) -> JobPosting:
        posted = job.get("job_posted_at_datetime_utc")
        return JobPosting(
            source=self.name,
            source_id=job["job_uid"],
            title=job["job_title"],
            company=job.get("employer_name") or "Unknown",
            location=job.get("job_location"),
            remote=job.get("job_is_remote"),
            description=job.get("job_description") or "",
            url=job["job_apply_link"],
            posted_at=datetime.fromisoformat(posted) if posted else None,
        )
