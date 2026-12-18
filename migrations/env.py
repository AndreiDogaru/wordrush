"""Alembic runs this file for every command, to connect to the database."""

import asyncio
import logging

from alembic import context
from sqlalchemy import Connection, pool
from sqlalchemy.ext.asyncio import create_async_engine

# Import every module that defines tables here, so autogenerate can see them.
import app.rooms.infrastructure  # noqa: F401  # pyright: ignore[reportUnusedImport]
from app.database import Base
from app.settings import get_settings

logging.basicConfig(level=logging.INFO, format="%(message)s")
logging.getLogger("alembic.runtime.plugins").setLevel(logging.WARNING)


def run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata)
    # Postgres can undo table changes, so a failed migration leaves nothing half done.
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    # NullPool: a one-off command needs one connection, not a pool kept open.
    engine = create_async_engine(get_settings().database_url, poolclass=pool.NullPool)
    try:
        async with engine.connect() as connection:
            # Alembic itself isn't async, so it runs inside run_sync.
            await connection.run_sync(run_migrations)
    finally:
        await engine.dispose()


asyncio.run(run_async_migrations())
