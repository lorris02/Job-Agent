"""Location filter for remote roles locked to other regions."""

import re

from job_agent.models import JobPosting

REGION_LOCKED = re.compile(
    r"\b(?:us|u\.s\.|usa|united\s+states|eu|europe|uk|emea|apac|asia)[\s-]+only\b"
    r"|\bmust\s+(?:be\s+)?(?:located|based|reside|live)\s+in\s+the\s+"
    r"(?:us|u\.s\.|united\s+states|eu|uk)\b"
    r"|\bremote\s*[(\-,:]\s*(?:us|usa|united\s+states|eu|europe|uk|emea|apac)\b",
    re.IGNORECASE,
)
CANADA_OPEN = re.compile(
    r"\b(?:canada|canadian|north\s+america|americas|worldwide|anywhere)\b",
    re.IGNORECASE,
)


def is_region_locked(posting: JobPosting) -> bool:
    """Check if a posting is locked to a region that excludes Canada.

    Args:
        posting: The posting to check.

    Returns:
        True when the text names a region lock and nothing opens it to Canada.
    """
    text = f"{posting.title}\n{posting.location or ''}\n{posting.description}"
    return REGION_LOCKED.search(text) is not None and CANADA_OPEN.search(text) is None
