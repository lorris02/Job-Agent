from datetime import datetime

from pydantic import BaseModel, ConfigDict, HttpUrl


class JobPosting(BaseModel):
    """A job posting in the one shape every source adapter returns."""

    model_config = ConfigDict(frozen=True)

    source: str
    source_id: str
    title: str
    company: str
    location: str | None
    remote: bool | None
    description: str
    url: HttpUrl
    posted_at: datetime | None
