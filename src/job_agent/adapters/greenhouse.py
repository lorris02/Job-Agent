"""Fetch postings from company career boards hosted on Greenhouse."""

import html
import logging
import re
from datetime import datetime
from typing import Any

import httpx

from job_agent.http_client import get_with_retry, make_client
from job_agent.models import JobPosting

BOARD_URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"
BOARDS = (
    "faire",
    "robinhood",
    "stripe",
    "dropbox",
    "reddit",
    "samsara",
    "lyft",
    "instacart",
    "affirm",
    "databricks",
    "greenhouse",
)
PLACE = re.compile(r"\b(canada|ontario|toronto|ottawa|waterloo|remote|anywhere)\b", re.IGNORECASE)
TAG = re.compile(r"<[^>]+>")
logger = logging.getLogger(__name__)


def html_to_text(content: str) -> str:
    """Turn Greenhouse's escaped HTML into plain text."""
    return " ".join(TAG.sub(" ", html.unescape(content)).split())


class GreenhouseSource:
    """Fetches Canadian and remote jobs from a list of Greenhouse boards."""

    name: str = "greenhouse"

    def __init__(
        self,
        boards: tuple[str, ...] = BOARDS,
        client: httpx.Client | None = None,
    ) -> None:
        """Set up the source.

        Args:
            boards: Board tokens, the company part of boards.greenhouse.io/<token>.
            client: HTTP client to use, so tests can pass a fake one.
        """
        self._boards = boards
        self._client = client or make_client()

    def fetch(self, query: str) -> list[JobPosting]:
        """Return every job on the boards located in Canada or remote.

        Boards can't be searched, so the query is ignored.
        """
        postings: list[JobPosting] = []
        for token in self._boards:
            try:
                response = get_with_retry(
                    self._client,
                    BOARD_URL.format(token=token),
                    params={"content": "true"},
                )
            except httpx.HTTPError:
                logger.exception("board %s failed", token)
                continue
            jobs: list[dict[str, Any]] = response.json()["jobs"]
            for job in jobs:
                location = (job.get("location") or {}).get("name") or ""
                if PLACE.search(location):
                    postings.append(self._to_posting(job, token, location))
        return postings

    def _to_posting(self, job: dict[str, Any], token: str, location: str) -> JobPosting:
        published = job.get("first_published") or job.get("updated_at")
        return JobPosting(
            source=self.name,
            source_id=str(job["id"]),
            title=job["title"],
            company=job.get("company_name") or token.title(),
            location=location,
            remote="remote" in location.lower(),
            description=html_to_text(job.get("content") or ""),
            url=job["absolute_url"],
            posted_at=datetime.fromisoformat(published) if published else None,
        )
