import inspect
import os
from collections.abc import AsyncIterator, Iterator
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from alembic.config import Config
from asgi_lifespan import LifespanManager
from httpx2 import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.clock.api import get_clock
from app.clock.domain import Clock
from app.database import Base
from app.main import app

# The test database and Redis database, kept apart from the ones used for playing.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://wordrush:wordrush@localhost:5432/wordrush_test",
)
TEST_REDIS_URL = os.environ.get("TEST_REDIS_URL", "redis://localhost:6379/1")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Run every `async def` test with AnyIO, without marking each one by hand."""
    for item in items:
        # getattr, because pytest doesn't say what type `function` has.
        if inspect.iscoroutinefunction(getattr(item, "function", None)):
            item.add_marker(pytest.mark.anyio)


@pytest.fixture
def anyio_backend() -> str:
    """Run async tests on asyncio, like the server does."""
    return "asyncio"


@pytest.fixture(scope="session", autouse=True)
def test_environment() -> Iterator[None]:
    """Point the app and Alembic at the test databases, and migrate once per run."""
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setenv("DATABASE_URL", TEST_DATABASE_URL)
        monkeypatch.setenv("REDIS_URL", TEST_REDIS_URL)
        monkeypatch.setenv("PUBLIC_URL", "http://test")
        command.upgrade(alembic_config(), "head")
        yield


def alembic_config() -> Config:
    return Config(toml_file="pyproject.toml")


class FakeClock:
    """A clock that only moves when a test tells it to."""

    def __init__(self) -> None:
        self.current = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

    def now(self) -> datetime:
        return self.current

    def advance(self, by: timedelta) -> None:
        self.current += by


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
async def client(clock: FakeClock) -> AsyncIterator[AsyncClient]:
    """An HTTP client for the app, which runs its startup and shutdown around it."""

    def get_fake_clock() -> Clock:
        return clock

    app.dependency_overrides[get_clock] = get_fake_clock
    try:
        # LifespanManager runs the app's startup and shutdown, which httpx doesn't.
        async with (
            LifespanManager(app) as manager,
            AsyncClient(
                transport=ASGITransport(app=manager.app), base_url="http://test"
            ) as client,
        ):
            yield client
    finally:
        app.dependency_overrides.clear()
        await empty_tables()


async def empty_tables() -> None:
    """Give the next test an empty database: faster than migrating for each test."""
    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    if not tables:
        return
    engine = create_async_engine(TEST_DATABASE_URL)
    try:
        async with engine.begin() as connection:
            await connection.execute(
                text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE")
            )
    finally:
        await engine.dispose()
