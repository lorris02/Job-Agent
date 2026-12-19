"""Database tables, as SQLAlchemy classes."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class every table inherits from."""


class Job(Base):
    """One real-world job, stored once however many sources list it."""

    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    company: Mapped[str] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(Text)
    remote: Mapped[bool | None]
    description: Mapped[str] = mapped_column(Text)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    filter_status: Mapped[str] = mapped_column(String(20), server_default="kept")
    drop_rule: Mapped[str | None] = mapped_column(String(30))

    listings: Mapped[list["Listing"]] = relationship(back_populates="job")


class Listing(Base):
    """One source's listing of a job, keyed by that source's own ID."""

    __tablename__ = "job_sources"
    __table_args__ = (UniqueConstraint("source", "source_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    source: Mapped[str] = mapped_column(String(50))
    source_id: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    job: Mapped[Job] = relationship(back_populates="listings")


class Score(Base):
    """The model's fit score for one job."""

    __tablename__ = "scores"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), unique=True)
    score: Mapped[int]
    summary: Mapped[str] = mapped_column(Text)
    enough_detail: Mapped[bool]
    matched_skills: Mapped[list[str]] = mapped_column(JSONB)
    missing_skills: Mapped[list[str]] = mapped_column(JSONB)
    model: Mapped[str] = mapped_column(String(50))
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(10, 6))
    scored_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
