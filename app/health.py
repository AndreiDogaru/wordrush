"""A route that says whether the app can reach what it depends on.

It has no domain, only infrastructure to check, so it is one module, not a package.
"""

import asyncio
from datetime import datetime
from enum import StrEnum

from fastapi import APIRouter, Response, status
from pydantic import BaseModel
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.clock.api import ClockDep
from app.database import SessionDep
from app.redis import RedisDep

router = APIRouter(tags=["health"])

# Give up on a service after this long, so the check itself can't hang.
TIMEOUT_SECONDS = 2


class ServiceStatus(StrEnum):
    OK = "ok"
    UNREACHABLE = "unreachable"


class HealthResponse(BaseModel):
    postgres: ServiceStatus
    redis: ServiceStatus
    time: datetime


async def check_postgres(session: SessionDep) -> ServiceStatus:
    try:
        async with asyncio.timeout(TIMEOUT_SECONDS):
            await session.execute(text("SELECT 1"))
    # OSError: nothing listening. TimeoutError: too slow. SQLAlchemyError: the rest.
    except (OSError, TimeoutError, SQLAlchemyError):
        return ServiceStatus.UNREACHABLE
    return ServiceStatus.OK


async def check_redis(redis: RedisDep) -> ServiceStatus:
    try:
        async with asyncio.timeout(TIMEOUT_SECONDS):
            # redis-py leaves ping's keyword arguments untyped, which strict mode flags.
            await redis.ping()  # pyright: ignore[reportUnknownMemberType]
    except (OSError, TimeoutError, RedisError):
        return ServiceStatus.UNREACHABLE
    return ServiceStatus.OK


@router.get(
    "/health",
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": HealthResponse,
            "description": "Postgres or Redis can't be reached",
        }
    },
)
async def get_health(
    session: SessionDep, redis: RedisDep, clock: ClockDep, response: Response
) -> HealthResponse:
    # gather runs both checks at the same time, so a slow one doesn't delay the other.
    postgres_status, redis_status = await asyncio.gather(
        check_postgres(session), check_redis(redis)
    )
    if ServiceStatus.UNREACHABLE in (postgres_status, redis_status):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthResponse(
        postgres=postgres_status, redis=redis_status, time=clock.now()
    )
