# 1. The stack

Date: 2026-12-18. Status: accepted.

## Context

The design (`docs/design.md`, "Technical decisions") chose the stack during planning. This records it, with the choices made while setting it up.

## Decision

- **Python 3.13 or later, uv**, with Ruff, strict Pyright and pytest, as in the todo app.
- **FastAPI** with `async def` routes, run with `fastapi dev`.
- **SQLAlchemy 2.0's async API with asyncpg**, not SQLModel. The FastAPI guide prefers SQLModel, but its async support is thin, and plain SQLAlchemy is what most projects use.
- **Alembic** with an async `migrations/env.py`. Settings live in `pyproject.toml`, as in the todo app.
- **Postgres 18 and Redis 8**, run by Docker Compose (OrbStack) during development and as service containers in CI. Their ports are bound to `127.0.0.1`, so devices on the same Wi-Fi can reach the app but not the database.
- **redis-py** (`redis.asyncio`) for Redis. **ARQ** for the worker, added in milestone 6.
- **pydantic-settings** for `DATABASE_URL`, `REDIS_URL` and `PUBLIC_URL`, defaulting to the Compose services.
- **A `Clock` protocol** for the time, so tests can control it.

## Consequences

- Tests need `docker compose up -d` running.
- Two Redis calls need `# pyright: ignore[reportUnknownMemberType]`, because redis-py leaves some keyword arguments untyped.
