"""Domain layer: where the time comes from. Imports only the standard library."""

from datetime import UTC, datetime
from typing import Protocol


class Clock(Protocol):
    """Domain code asks this for the time, so tests can control it."""

    def now(self) -> datetime:
        """The current time, in UTC."""
        ...


class SystemClock:
    """The real time."""

    def now(self) -> datetime:
        return datetime.now(UTC)
