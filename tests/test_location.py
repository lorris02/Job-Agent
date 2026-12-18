"""Tests for the location filter."""

import pytest
from pydantic import HttpUrl

from job_agent.filters.location import is_region_locked
from job_agent.filters.rules import drop_reason
from job_agent.models import JobPosting


def make_posting(location: str | None = None, description: str = "") -> JobPosting:
    """Build a posting with only the fields the location filter reads."""
    return JobPosting(
        source="adzuna",
        source_id="1",
        title="Junior Developer",
        company="Acme",
        location=location,
        remote=None,
        description=description,
        url=HttpUrl("https://example.com/job/1"),
        posted_at=None,
    )


@pytest.mark.parametrize(
    ("location", "description"),
    [
        (None, "This role is remote (US)."),
        (None, "Candidates must be located in the United States."),
        (None, "Open to EU only applicants."),
        (None, "Remote - EMEA."),
        ("Remote - US", ""),
    ],
)
def test_region_locked_dropped(location: str | None, description: str) -> None:
    """Remote roles locked to another region are flagged."""
    assert is_region_locked(make_posting(location, description))


@pytest.mark.parametrize(
    ("location", "description"),
    [
        (None, "Remote (US or Canada)."),
        (None, "Fully remote, work from anywhere."),
        (None, "Remote across North America."),
        ("Toronto, Ontario", "Hybrid, 2 days a week in the office. Join us."),
    ],
)
def test_open_to_canada_kept(location: str | None, description: str) -> None:
    """Roles open to Canada or based here are not flagged."""
    assert not is_region_locked(make_posting(location, description))


def test_drop_reason_names_location() -> None:
    """drop_reason reports the location rule."""
    posting = make_posting(description="Must reside in the US.")
    assert drop_reason(posting) == "location"
