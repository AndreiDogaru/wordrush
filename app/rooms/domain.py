"""Domain layer: rooms, players and their rules. Imports only the standard library."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Self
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


def new_room_code() -> str:
    """A random room code: ROOM_CODE_LENGTH characters from ROOM_CODE_ALPHABET."""
    raise NotImplementedError


def new_player_token() -> str:
    """A random secret for a player's browser to keep, safe to put in a header."""
    raise NotImplementedError


def hash_token(token: str) -> str:
    """The SHA-256 hash of a token, as 64 hex characters. Only this is stored."""
    raise NotImplementedError


def clean_nickname(nickname: str) -> str:
    """The nickname without surrounding spaces. Refuses empty and too long ones."""
    raise NotImplementedError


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
        raise NotImplementedError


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
        raise NotImplementedError

    @property
    def present_players(self) -> list[Player]:
        """The players who haven't left, in join order."""
        raise NotImplementedError

    @property
    def host(self) -> Player | None:
        raise NotImplementedError

    def join(self, nickname: str, token_hash: str, now: datetime) -> Player:
        """Add a player and return them. They become host if the room has none."""
        raise NotImplementedError

    def leave(self, player_id: UUID, now: datetime) -> None:
        """Mark a player as left. If they were host, the next to join takes over."""
        raise NotImplementedError
