"""Tests for the hard filter rules."""

import pytest
from pydantic import HttpUrl

from job_agent.filters.rules import drop_reason, min_years
from job_agent.models import JobPosting


def make_posting(title: str = "Junior Developer", description: str = "") -> JobPosting:
    """Build a posting with only the fields the filters read."""
    return JobPosting(
        source="adzuna",
        source_id="1",
        title=title,
        company="Acme",
        location="Toronto, ON",
        remote=None,
        description=description,
        url=HttpUrl("https://example.com/job/1"),
        posted_at=None,
    )


@pytest.mark.parametrize(
    "title",
    [
        "Senior Developer",
        "Sr. Software Engineer",
        "Team Lead, Data",
        "Staff Engineer",
        "Distinguished Developer",
        "Java Developer - Assistant Vice President",
        "Software Development Engineer II",
    ],
)
def test_senior_titles_dropped(title: str) -> None:
    """Titles with a seniority word are dropped."""
    assert drop_reason(make_posting(title=title)) == "seniority"


@pytest.mark.parametrize(
    "title",
    [
        "Junior Developer",
        "Staffing Systems Developer",
        "Software Developer",
        "Analyst, IT Solutions 1",
    ],
)
def test_other_titles_kept(title: str) -> None:
    """Titles without a seniority word are kept."""
    assert drop_reason(make_posting(title=title)) is None


@pytest.mark.parametrize(
    "description",
    [
        "French is required for this role.",
        "Bilingual (English/French) required.",
        "Poste bilingue au centre-ville.",
    ],
)
def test_french_required_dropped(description: str) -> None:
    """Postings that need French are dropped."""
    assert drop_reason(make_posting(description=description)) == "french"


@pytest.mark.parametrize(
    "description",
    ["French is an asset.", "Being bilingual is an asset.", "Bilingual is a plus."],
)
def test_french_asset_kept(description: str) -> None:
    """French as a bonus is kept."""
    assert drop_reason(make_posting(description=description)) is None


@pytest.mark.parametrize(
    "description",
    [
        "3+ years of experience with Python.",
        "3-5 years experience in SQL.",
        "Minimum 4 years of relevant experience.",
    ],
)
def test_too_many_years_dropped(description: str) -> None:
    """Postings asking for more than 2 years are dropped."""
    assert drop_reason(make_posting(description=description)) == "experience"


@pytest.mark.parametrize(
    "description",
    [
        "1-2 years of experience with Python.",
        "2 years of experience.",
        "This is a 3 year contract.",
        "Experience with Python is a plus.",
    ],
)
def test_few_years_kept(description: str) -> None:
    """Postings within 2 years, or with no years tied to experience, are kept."""
    assert drop_reason(make_posting(description=description)) is None


def test_min_years_takes_highest() -> None:
    """The highest stated minimum wins."""
    text = "1-2 years of experience with Python and 4 years of experience with SQL."
    assert min_years(text) == 4


def test_min_years_none_without_numbers() -> None:
    """No years mentioned gives None."""
    assert min_years("Experience with Python is a plus.") is None


def test_max_years_can_change() -> None:
    """A higher cap keeps a posting the default would drop."""
    posting = make_posting(description="3 years of experience.")
    assert drop_reason(posting, max_years=3) is None


@pytest.mark.parametrize(
    "description",
    [
        "Must be currently enrolled in a post-secondary program.",
        "This is a co-op student placement.",
        "For students returning to school in the fall.",
        "Through pursuit of a Bachelor\u2019s or Master\u2019s degree in computer science.",
    ],
)
def test_enrollment_dropped(description: str) -> None:
    """Roles that need school enrollment are dropped."""
    assert drop_reason(make_posting(description=description)) == "enrollment"


@pytest.mark.parametrize(
    "description", ["Open to recent graduates.", "New grads welcome to apply."]
)
def test_recent_grads_kept(description: str) -> None:
    """Roles open to recent grads are kept."""
    assert drop_reason(make_posting(description=description)) is None


@pytest.mark.parametrize(
    "title",
    [
        "Tech Recruitment Specialist",
        "Product Owner",
        "CPQ Specialist (Infor)",
        "Junior Operations Assistant",
        "Sales Development Representative",
    ],
)
def test_off_target_titles_dropped(title: str) -> None:
    """Non-dev roles are dropped by title."""
    assert drop_reason(make_posting(title=title)) == "off_target"


@pytest.mark.parametrize("title", ["Salesforce Developer", "Junior Data Analyst", "QA Analyst"])
def test_near_miss_titles_kept(title: str) -> None:
    """Titles that only look close to off-target ones are kept."""
    assert drop_reason(make_posting(title=title)) is None


@pytest.mark.parametrize(
    "title",
    ["Développeur(se) Logiciel Android", "Stagiaire en ingénierie (été 2027)"],
)
def test_french_titles_dropped(title: str) -> None:
    """French-language titles are dropped as French-required."""
    assert drop_reason(make_posting(title=title)) == "french"


@pytest.mark.parametrize(
    "title",
    [
        "Customer Experience Associate",
        "Account Development Representative",
        "Licensing Specialist I",
    ],
)
def test_non_tech_titles_dropped(title: str) -> None:
    """Titles that name no tech role are dropped."""
    assert drop_reason(make_posting(title=title)) == "not_tech"
