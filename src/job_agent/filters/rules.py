"""Hard filters that drop postings he can't or won't apply to."""

import re

from job_agent.filters.location import is_region_locked
from job_agent.models import JobPosting

MAX_YEARS = 2

SENIOR_TITLE = re.compile(
    r"\b(senior|sr|lead|staff|principal|manager|director|architect"
    r"|distinguished|head|vp|avp|vice\s+president)\b"
    r"|\b(ii|iii|iv)\b",
    re.IGNORECASE,
)
OFF_TARGET_TITLE = re.compile(
    r"\b(recruit\w*|talent\s+acquisition|product\s+owner|scrum\s+master"
    r"|cpq|operations\s+assistant|sales|account\s+executive|customer\s+service)\b",
    re.IGNORECASE,
)
FRENCH_REQUIRED = re.compile(
    r"\bfrench\s+(is\s+)?(required|mandatory|essential)\b"
    r"|\bbilingue\b"
    r"|\bbilingual\b(?!\W+(is\s+)?(an?\s+)?(asset|plus|preferred))",
    re.IGNORECASE,
)
YEARS_EXPERIENCE = re.compile(
    r"(\d{1,2})\s*\+?\s*(?:(?:-|to)\s*\d{1,2}\s*)?(?:years?|yrs?)\b(?:\W+\w+){0,4}?\W+experience",
    re.IGNORECASE,
)
ENROLLMENT = re.compile(
    r"\bcurrently\s+enrolled\b"
    r"|\breturning\s+to\s+(school|studies)\b"
    r"|\bmust\s+be\s+(a\s+)?(current\s+|full-time\s+)?student\b"
    r"|\bco-?op\s+(student|program|placement|term)\b",
    re.IGNORECASE,
)


def min_years(text: str) -> int | None:
    """Return the highest minimum years of experience the text asks for, or None if none."""
    years = [int(match.group(1)) for match in YEARS_EXPERIENCE.finditer(text)]
    return max(years) if years else None


def drop_reason(posting: JobPosting, max_years: int = MAX_YEARS) -> str | None:
    """Return the name of the first rule that drops the posting, or None to keep it."""
    if SENIOR_TITLE.search(posting.title):
        return "seniority"
    if OFF_TARGET_TITLE.search(posting.title):
        return "off_target"
    if is_region_locked(posting):
        return "location"
    text = f"{posting.title}\n{posting.description}"
    if FRENCH_REQUIRED.search(text):
        return "french"
    years = min_years(text)
    if years is not None and years > max_years:
        return "experience"
    if ENROLLMENT.search(text):
        return "enrollment"
    return None
