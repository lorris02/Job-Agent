"""Shared test fixtures."""

from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine, make_url, text
from sqlalchemy.orm import Session

from job_agent.config import Settings
from job_agent.db.tables import Base


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """Create a fresh test database with every table, and drop it after the test run."""
    url = make_url(Settings().database_url.get_secret_value())
    admin = create_engine(url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text("DROP DATABASE IF EXISTS jobagent_test"))
        connection.execute(text("CREATE DATABASE jobagent_test"))
    test_engine = create_engine(url.set(database="jobagent_test"))
    Base.metadata.create_all(test_engine)
    yield test_engine
    test_engine.dispose()
    with admin.connect() as connection:
        connection.execute(text("DROP DATABASE jobagent_test"))
    admin.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """Give each test a session whose changes are rolled back afterwards."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(bind=connection) as db_session:
            yield db_session
        transaction.rollback()
