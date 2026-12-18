"""API layer: hands the clock to routes. Tests replace get_clock with a fake."""

from typing import Annotated

from fastapi import Depends

from app.clock.domain import Clock, SystemClock


def get_clock() -> Clock:
    return SystemClock()


type ClockDep = Annotated[Clock, Depends(get_clock, scope="lifespan")]
