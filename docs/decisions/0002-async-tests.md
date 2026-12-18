# 2. Async tests through httpx2

Date: 2026-12-18. Status: accepted.

## Context

The todo app tested with FastAPI's synchronous `TestClient`. This project is async throughout, and later tests will need to run things at the same time (two players submitting at once).

## Decision

- Tests are `async def`, run by AnyIO's pytest plugin on asyncio. `tests/conftest.py` marks every async test automatically.
- HTTP tests use `httpx2.AsyncClient` with `ASGITransport`, as the FastAPI guide recommends for async tests. `httpx2` replaces `httpx`.
- `asgi-lifespan`'s `LifespanManager` runs the app's startup and shutdown around each client, because `ASGITransport` doesn't, and the lifespan-scoped dependencies (settings, engine, Redis, clock) need it.
- How to test WebSockets is decided in milestone 4.

## Consequences

- Tests can `await` and use `asyncio.gather` directly.
- The sync test for migrations stays sync, because Alembic's `env.py` starts its own event loop.
