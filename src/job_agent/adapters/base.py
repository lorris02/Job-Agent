from typing import Protocol

from job_agent.models import JobPosting


class JobSource(Protocol):
    """The contract every job source adapter follows."""

    name: str

    def fetch(self, query: str) -> list[JobPosting]:
        """Return recent postings for one search query, in the shared JobPosting shape."""
        ...
