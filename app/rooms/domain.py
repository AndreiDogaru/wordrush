"""Domain layer: rooms, players and their rules. Imports only the standard library."""

import hashlib
import secrets
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol, Self
from uuid import UUID, uuid4

MAX_PLAYERS = 8
NICKNAME_MAX_LENGTH = 20
ROOM_CODE_LENGTH = 10
# Digits and lowercase letters, without the look-alikes 0/o, 1/l/i, so a code read
# aloud or typed from a phone comes out right. 31 characters, 10 of them: about
# 50 bits, far too many codes to guess.
ROOM_CODE_ALPHABET = "23456789abcdefghjkmnpqrstuvwxyz"


class EmptyNicknameError(Exception):
    """Raised when a nickname is empty, or only spaces."""


class NicknameTooLongError(Exception):
    """Raised when a nickname is longer than NICKNAME_MAX_LENGTH, once trimmed."""


class NicknameTakenError(Exception):
    """Raised when a player in the room already has the nickname, ignoring case."""


class RoomFullError(Exception):
    """Raised when MAX_PLAYERS players who haven't left are already in the room."""


class PlayerNotInRoomError(Exception):
    """Raised when a player isn't in the room, or has already left it."""


class RoomNotFoundError(Exception):
    """Raised when no room has the requested code."""


class InvalidPlayerTokenError(Exception):
    """Raised when a token belongs to no player in the room who hasn't left."""


def new_room_code() -> str:
    """A random room code: ROOM_CODE_LENGTH characters from ROOM_CODE_ALPHABET."""
    return "".join(secrets.choice(ROOM_CODE_ALPHABET) for _ in range(ROOM_CODE_LENGTH))


def new_player_token() -> str:
    """A random secret for a player's browser to keep, safe to put in a header."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """The SHA-256 hash of a token, as 64 hex characters. Only this is stored."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def clean_nickname(nickname: str) -> str:
    """The nickname without surrounding spaces. Refuses empty and too long ones."""
    nickname = nickname.strip()
    if not nickname:
        raise EmptyNicknameError
    if len(nickname) > NICKNAME_MAX_LENGTH:
        raise NicknameTooLongError
    return nickname


@dataclass(kw_only=True)
class Player:
    nickname: str
    # 1 for the room's creator, 2 for the next player to join, and so on.
    join_number: int
    token_hash: str
    joined_at: datetime
    left_at: datetime | None = None
    id: UUID = field(default_factory=uuid4)

    @property
    def has_left(self) -> bool:
        """True if the player has left the room."""
        return self.left_at is not None


@dataclass(kw_only=True)
class Room:
    code: str
    created_at: datetime
    # Everyone who ever joined, in join order, including players who left.
    players: list[Player] = field(default_factory=list[Player])
    # None once every player has left.
    host_id: UUID | None = None
    id: UUID = field(default_factory=uuid4)

    @classmethod
    def create(cls, code: str, nickname: str, token_hash: str, now: datetime) -> Self:
        """A new room whose only player, its creator, is the host."""
        creator = Player(
            nickname=clean_nickname(nickname),
            join_number=1,
            token_hash=token_hash,
            joined_at=now,
        )
        return cls(
            code=code,
            created_at=now,
            players=[creator],
            host_id=creator.id,
        )

    @property
    def present_players(self) -> list[Player]:
        """The players who haven't left, in join order."""
        return [player for player in self.players if not player.has_left]

    @property
    def host(self) -> Player | None:
        """The player who is currently the host, or None if the room is empty."""
        return self._find(self.host_id)

    def join(self, nickname: str, token_hash: str, now: datetime) -> Player:
        """Add a player and return them. They become host if the room has none."""
        # Check what was sent before the room's state, and only ever use the clean form.
        nickname = clean_nickname(nickname)
        if len(self.present_players) >= MAX_PLAYERS:
            raise RoomFullError
        if any(
            other.nickname.casefold() == nickname.casefold()
            for other in self.present_players
        ):
            raise NicknameTakenError
        # From everyone who ever joined, so a number is never given out twice.
        last_number = max((other.join_number for other in self.players), default=0)
        player = Player(
            nickname=nickname,
            join_number=last_number + 1,
            token_hash=token_hash,
            joined_at=now,
        )
        self.players.append(player)
        if self.host_id is None:
            self.host_id = player.id
        return player

    def leave(self, player_id: UUID, now: datetime) -> None:
        """Mark a player as left. If they were host, the next to join takes over."""
        player = self._find(player_id)
        if player is None or player.has_left:
            raise PlayerNotInRoomError
        player.left_at = now
        if self.host_id == player_id:
            remaining = self.present_players
            self.host_id = remaining[0].id if remaining else None

    def _find(self, player_id: UUID | None) -> Player | None:
        """The player with this id, whether or not they left, or None."""
        return next((player for player in self.players if player.id == player_id), None)


class RoomRepository(Protocol):
    """Where rooms are kept. A room always comes with all its players, left or not."""

    async def add(self, room: Room) -> None:
        """Store a new room and its players."""
        ...

    async def get_by_code(self, code: str, *, for_update: bool = False) -> Room | None:
        """The room with this code, or None.

        for_update=True locks the room until the request's transaction ends, so two
        requests changing the same room take turns instead of overwriting each other.
        """
        ...

    async def save(self, room: Room) -> None:
        """Store the changes to a room: new players, players who left, the host."""
        ...
