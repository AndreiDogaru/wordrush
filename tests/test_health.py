from datetime import timedelta

import pytest
from asgi_lifespan import LifespanManager
from httpx2 import ASGITransport, AsyncClient

from app.main import app
from tests.conftest import FakeClock


async def test_health_reports_that_postgres_and_redis_are_reachable(
    client: AsyncClient,
) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json()["postgres"] == "ok"
    assert response.json()["redis"] == "ok"


async def test_health_reports_the_time_from_the_clock(
    client: AsyncClient, clock: FakeClock
) -> None:
    response = await client.get("/health")

    assert response.json()["time"] == "2026-01-01T12:00:00Z"


async def test_health_time_moves_when_the_clock_does(
    client: AsyncClient, clock: FakeClock
) -> None:
    clock.advance(timedelta(minutes=1, seconds=30))

    response = await client.get("/health")

    assert response.json()["time"] == "2026-01-01T12:01:30Z"


async def get_health_with(
    monkeypatch: pytest.MonkeyPatch, variable: str, url: str
) -> tuple[int, dict[str, str]]:
    """Start the app with one service pointed at a port where nothing listens."""
    monkeypatch.setenv(variable, url)
    async with (
        LifespanManager(app) as manager,
        AsyncClient(
            transport=ASGITransport(app=manager.app), base_url="http://test"
        ) as client,
    ):
        response = await client.get("/health")
    return response.status_code, response.json()


async def test_health_answers_503_when_redis_is_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    status, body = await get_health_with(
        monkeypatch, "REDIS_URL", "redis://localhost:1/0"
    )

    assert status == 503
    assert body["redis"] == "unreachable"
    assert body["postgres"] == "ok"


async def test_health_answers_503_when_postgres_is_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    status, body = await get_health_with(
        monkeypatch,
        "DATABASE_URL",
        "postgresql+asyncpg://wordrush:wordrush@localhost:1/wordrush_test",
    )

    assert status == 503
    assert body["postgres"] == "unreachable"
    assert body["redis"] == "ok"
