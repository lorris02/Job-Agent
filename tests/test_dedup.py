"""Tests for the dedup matcher."""

import pytest

from job_agent.dedup import JobKey, make_key, normalize, same_job

Row = tuple[str, str, str | None]

MATCHES: list[tuple[Row, Row]] = [
    (
        ("Acme", "Software Engineer", "Toronto, ON"),
        ("Acme", "Software Engineer", "Toronto, ON"),
    ),
    (
        ("Acme Inc.", "Software Engineer", "Toronto, ON"),
        ("ACME", "Software Engineer", "Toronto, ON"),
    ),
    (
        ("Acme", "Engineer, Software", "Toronto, ON"),
        ("Acme", "Software Engineer", "Toronto, ON"),
    ),
    (
        ("Acme", "Software Engineer", "Toronto, ON"),
        ("Acme", "Software Engineer", "Toronto, Ontario, Canada"),
    ),
    (
        ("Acme", "Software Engineer", None),
        ("Acme", "Software Engineer", "Toronto, ON"),
    ),
    (
        ("Royal Bank of Canada", "Junior Software Developer", "Toronto, ON"),
        ("RBC", "Junior Software Developer", "Toronto, ON"),
    ),
    (
        ("TD Bank", "Software Engineer I", "Toronto, ON"),
        ("TD", "Software Engineer 1", "Toronto, ON"),
    ),
    (
        ("KOHO", "Data Analyst - Remote", "Remote, Canada"),
        ("KOHO", "Data Analyst", "Canada (Remote)"),
    ),
]

NON_MATCHES: list[tuple[Row, Row]] = [
    (
        ("Acme", "Software Engineer", "Toronto, ON"),
        ("Globex", "Software Engineer", "Toronto, ON"),
    ),
    (
        ("Acme", "Software Engineer", "Toronto, ON"),
        ("Acme", "Software Engineer II", "Toronto, ON"),
    ),
    (
        ("Acme", "Software Engineer", "Toronto, ON"),
        ("Acme", "Software Engineer", "Vancouver, BC"),
    ),
    (
        ("Unknown", "Software Engineer", "Toronto, ON"),
        ("Unknown", "Software Engineer", "Toronto, ON"),
    ),
]


def test_normalize_cleans_text() -> None:
    """Lowercases, drops punctuation and squeezes spaces."""
    assert normalize("  Software   Engineer, II ") == "software engineer ii"


def test_normalize_none_is_empty() -> None:
    """Treats a missing value as empty text."""
    assert normalize(None) == ""


def test_make_key_strips_company_suffix() -> None:
    """Drops legal suffixes like Inc. from the company name."""
    key = make_key("Acme, Inc.", "Software Engineer", "Toronto, ON")
    assert key == JobKey("acme", "software engineer", "toronto")


def test_province_and_country_ignored() -> None:
    a = make_key("Robinhood", "Software Developer, Compute", "Toronto, Ontario")
    b = make_key("Robinhood", "Software Developer, Compute", "Toronto, Canada")
    assert a.location == b.location == "toronto"


@pytest.mark.parametrize(("a", "b"), MATCHES)
def test_same_job_matches(a: Row, b: Row) -> None:
    """Treats small wording differences as the same job."""
    assert same_job(make_key(*a), make_key(*b))


@pytest.mark.parametrize(("a", "b"), NON_MATCHES)
def test_same_job_non_matches(a: Row, b: Row) -> None:
    """Keeps different jobs apart."""
    assert not same_job(make_key(*a), make_key(*b))
