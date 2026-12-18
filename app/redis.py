"""The Redis connection, shared by every feature."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis

from app.settings import SettingsDep


async def get_redis(settings: SettingsDep) -> AsyncIterator[Redis]:
    """Open a pool of connections when the app starts, and close it when it stops."""
    # redis-py leaves from_url's keyword arguments untyped, which strict mode flags.
    client = Redis.from_url(settings.redis_url)  # pyright: ignore[reportUnknownMemberType]
    yield client
    await client.aclose()


type RedisDep = Annotated[Redis, Depends(get_redis, scope="lifespan")]
