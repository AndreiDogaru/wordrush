"""Application layer: what a player can do with rooms, one method per use case."""

from dataclasses import dataclass

from app.clock.domain import Clock
from app.rooms.domain import Player, Room, RoomRepository


@dataclass(frozen=True, kw_only=True)
class NewPlayer:
    """A player who just created or joined a room, with the token to hand back.

    This is the only time the token itself exists: only its hash is stored.
    """

    room: Room
    player: Player
    token: str


@dataclass(frozen=True, kw_only=True)
class PlayerInRoom:
    """A player proved by their token, and the room they're in."""

    room: Room
    player: Player


class RoomService:
    def __init__(self, repository: RoomRepository, clock: Clock) -> None:
        self._repository = repository
        self._clock = clock

    async def create(self, nickname: str) -> NewPlayer:
        """Create a room with a new code. Its creator is the host."""
        raise NotImplementedError

    async def join(self, code: str, nickname: str) -> NewPlayer:
        """Join the room with this code. Raises RoomNotFoundError if there's none."""
        raise NotImplementedError

    async def authenticate(self, code: str, token: str) -> PlayerInRoom:
        """The player in this room with this token, who hasn't left.

        Raises RoomNotFoundError, or InvalidPlayerTokenError when the token belongs
        to nobody in this room, belongs to another room, or to a player who left.
        """
        raise NotImplementedError

    async def leave(self, code: str, token: str) -> None:
        """The player with this token leaves the room, for good."""
        raise NotImplementedError
