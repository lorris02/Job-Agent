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
SMALL_WORDS = frozenset({"of", "the", "and"})
TITLE_DROP_WORDS = frozenset({"remote", "hybrid", "onsite"})
LEVEL_NUMERALS = {"i": "1", "ii": "2", "iii": "3", "iv": "4"}
NON_WORD = re.compile(r"[^\w\s]")
REGION = re.compile(
    r"\b(canada|united states|usa|ontario|quebec|british columbia|alberta|manitoba|"
    r"saskatchewan|nova scotia|new brunswick|prince edward island|"
    r"newfoundland and labrador|on|qc|bc|ab|mb|sk|ns|nb|pe|nl)\b"
)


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


def location_key(location: str | None) -> str:
    """Normalize a location and drop province and country words."""
    text = normalize(location)
    city = " ".join(REGION.sub(" ", text).split())
    return city or text


def make_key(company: str, title: str, location: str | None) -> JobKey:
    """Build a match key, with legal suffixes and work-mode words removed."""
    company_words = [word for word in normalize(company).split() if word not in COMPANY_SUFFIXES]
    title_words = [
        LEVEL_NUMERALS.get(word, word)
        for word in normalize(title).split()
        if word not in TITLE_DROP_WORDS
    ]
    return JobKey(" ".join(company_words), " ".join(title_words), location_key(location))


def companies_match(a: str, b: str) -> bool:
    """Check if two normalized company names are the same company."""
    if fuzz.ratio(a, b) >= COMPANY_MIN:
        return True
    shorter, longer = sorted((a.split(), b.split()), key=len)
    if longer[: len(shorter)] == shorter:
        return True
    initials = "".join(word[0] for word in longer if word not in SMALL_WORDS)
    return len(shorter) == 1 and len(initials) >= 2 and shorter[0] == initials


def same_job(a: JobKey, b: JobKey) -> bool:
    """Check if two keys describe the same job.

    Args:
        a: The first job's key.
        b: The second job's key.

    Returns:
        True when company, title and location all match closely enough.
    """
    if {a.company, b.company} & {"", "unknown"}:
        return False
    if not companies_match(a.company, b.company):
        return False
    if fuzz.token_sort_ratio(a.title, b.title) < TITLE_MIN:
        return False
    if a.location and b.location:
        return fuzz.token_set_ratio(a.location, b.location) >= LOCATION_MIN
    return True
