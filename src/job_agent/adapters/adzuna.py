from datetime import datetime
from typing import Any

import httpx

from job_agent.http_client import get_with_retry, make_client
from job_agent.models import JobPosting

ADZUNA_URL = "https://api.adzuna.com/v1/api/jobs/ca/search/{page}"
RESULTS_PER_PAGE = 50


class AdzunaSource:
    """Fetches recent Canadian postings from the Adzuna search API."""

    name: str = "adzuna"

    def __init__(
        self,
        app_id: str,
        app_key: str,
        where: str = "Ontario",
        max_days_old: int = 1,
        max_pages: int = 3,
        client: httpx.Client | None = None,
    ) -> None:
        """Set up the source.

        Args:
            app_id: Adzuna application ID.
            app_key: Adzuna application key.
            where: Location to search in.
            max_days_old: Only return postings at most this many days old.
            max_pages: Stop after this many pages per query.
            client: HTTP client to use, so tests can pass a fake one.
        """
        self._app_id = app_id
        self._app_key = app_key
        self._where = where
        self._max_days_old = max_days_old
        self._max_pages = max_pages
        self._client = client or make_client()

    def fetch(self, query: str) -> list[JobPosting]:
        """Return postings for one query, reading pages until they run out or hit max_pages."""
        postings: list[JobPosting] = []
        for page in range(1, self._max_pages + 1):
            results = self._get_page(query, page)
            postings.extend(self._to_posting(result) for result in results)
            if len(results) < RESULTS_PER_PAGE:
                break
        return postings

    def _get_page(self, query: str, page: int) -> list[dict[str, Any]]:
        url = ADZUNA_URL.format(page=page)
        params: dict[str, str | int] = {
            "app_id": self._app_id,
            "app_key": self._app_key,
            "what": query,
            "where": self._where,
            "max_days_old": self._max_days_old,
            "results_per_page": RESULTS_PER_PAGE,
        }
        response = get_with_retry(self._client, url, params=params)
        results: list[dict[str, Any]] = response.json()["results"]
        return results

    def _to_posting(self, result: dict[str, Any]) -> JobPosting:
        return JobPosting(
            source=self.name,
            source_id=result["id"],
            title=result["title"],
            company=result.get("company", {}).get("display_name", "Unknown"),
            location=result["location"]["display_name"],
            remote=None,
            description=result["description"],
            url=result["redirect_url"],
            posted_at=datetime.fromisoformat(result["created"]),
        )
