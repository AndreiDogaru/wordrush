"""The database connection, shared by every feature."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.settings import SettingsDep


class Base(DeclarativeBase):
    """The parent of every table class, so Alembic and the tests can find them all."""


async def get_engine(settings: SettingsDep) -> AsyncIterator[AsyncEngine]:
    """Open a pool of connections when the app starts, and close it when it stops."""
    engine = create_async_engine(settings.database_url)
    yield engine
    await engine.dispose()


type EngineDep = Annotated[AsyncEngine, Depends(get_engine, scope="lifespan")]


async def get_session(engine: EngineDep) -> AsyncIterator[AsyncSession]:
    """Run each request in one transaction: save everything, or nothing on error."""
    # expire_on_commit=False keeps loaded objects usable after the commit. Reloading
    # them would need an await, which can't happen when an attribute is read.
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session
        await session.commit()


# "function" saves before the response is sent, so a 200 means it really was saved.
type SessionDep = Annotated[AsyncSession, Depends(get_session, scope="function")]
