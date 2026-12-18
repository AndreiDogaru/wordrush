"""Application layer: what a player can do with rooms, one method per use case."""

from dataclasses import dataclass

from app.clock.domain import Clock
from app.rooms.domain import (
    InvalidPlayerTokenError,
    Player,
    Room,
    RoomNotFoundError,
    RoomRepository,
    hash_token,
    new_player_token,
    new_room_code,
)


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
        token = new_player_token()
        room = Room.create(
            code=new_room_code(),
            nickname=nickname,
            token_hash=hash_token(token),
            now=self._clock.now(),
        )
        await self._repository.add(room)
        return NewPlayer(room=room, player=room.players[0], token=token)

    async def join(self, code: str, nickname: str) -> NewPlayer:
        """Join the room with this code. Raises RoomNotFoundError if there's none."""
        room = await self._repository.get_by_code(code, for_update=True)
        if room is None:
            raise RoomNotFoundError(code)
        token = new_player_token()
        new_player = room.join(
            nickname=nickname, token_hash=hash_token(token), now=self._clock.now()
        )
        await self._repository.save(room)
        return NewPlayer(room=room, player=new_player, token=token)

    async def authenticate(self, code: str, token: str) -> PlayerInRoom:
        """The player in this room with this token, who hasn't left.

        Raises RoomNotFoundError, or InvalidPlayerTokenError when the token belongs
        to nobody in this room, belongs to another room, or to a player who left.
        """
        room = await self._repository.get_by_code(code)
        if room is None:
            raise RoomNotFoundError(code)
        return PlayerInRoom(room=room, player=_player_with_token(room, token))

    async def leave(self, code: str, token: str) -> None:
        """The player with this token leaves the room, for good."""
        # Locked like join, so a leave and a join can't overwrite each other's host.
        room = await self._repository.get_by_code(code, for_update=True)
        if room is None:
            raise RoomNotFoundError(code)
        player = _player_with_token(room, token)
        room.leave(player.id, now=self._clock.now())
        await self._repository.save(room)


def _player_with_token(room: Room, token: str) -> Player:
    """The player in the room with this token who hasn't left."""
    token_hash = hash_token(token)
    for player in room.present_players:
        if player.token_hash == token_hash:
            return player
    raise InvalidPlayerTokenError
