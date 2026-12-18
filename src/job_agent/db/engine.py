"""Database engine and session setup."""

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from job_agent.config import Settings


def make_engine(settings: Settings) -> Engine:
    """Return a SQLAlchemy engine for the configured database."""
    return create_engine(settings.database_url.get_secret_value(), pool_pre_ping=True)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Return a factory that opens database sessions on the given engine."""
    return sessionmaker(engine, expire_on_commit=False)
