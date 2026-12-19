from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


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


class FitScore(BaseModel):
    """How well a job fits the resume, as judged by the model."""

    score: int = Field(ge=0, le=100)
    summary: str = Field(max_length=500)
    matched_skills: list[str]
    missing_skills: list[str]
    enough_detail: bool
