"""Decide whether two postings are the same job."""

import re
from typing import NamedTuple

from rapidfuzz import fuzz

COMPANY_MIN = 90
TITLE_MIN = 95
LOCATION_MIN = 80
COMPANY_SUFFIXES = frozenset(
    {"inc", "incorporated", "ltd", "limited", "llc", "corp", "corporation", "co"}
)
NON_WORD = re.compile(r"[^\w\s]")


class JobKey(NamedTuple):
    """The normalized fields used to match jobs."""

    company: str
    title: str
    location: str


def normalize(text: str | None) -> str:
    """Lowercase, drop punctuation and squeeze spaces."""
    if not text:
        return ""
    return " ".join(NON_WORD.sub(" ", text.lower()).split())


def make_key(company: str, title: str, location: str | None) -> JobKey:
    """Build a match key, with legal suffixes like Inc removed from the company."""
    company_words = [word for word in normalize(company).split() if word not in COMPANY_SUFFIXES]
    return JobKey(" ".join(company_words), normalize(title), normalize(location))


def same_job(a: JobKey, b: JobKey) -> bool:
    """Check if two keys describe the same job.

    Args:
        a: The first job's key.
        b: The second job's key.

    Returns:
        True when company, title and location all match closely enough.
    """
    if a.company in {"", "unknown"}:
        return False
    if fuzz.ratio(a.company, b.company) < COMPANY_MIN:
        return False
    if fuzz.token_sort_ratio(a.title, b.title) < TITLE_MIN:
        return False
    if a.location and b.location:
        return fuzz.token_set_ratio(a.location, b.location) >= LOCATION_MIN
    return True
