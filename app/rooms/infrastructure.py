"""Infrastructure layer: how rooms and players are stored in Postgres."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.rooms.domain import NICKNAME_MAX_LENGTH, ROOM_CODE_LENGTH, Room

# A SHA-256 hash written as hex is always 64 characters.
TOKEN_HASH_LENGTH = 64


class RoomTable(Base):
    __tablename__ = "rooms"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(ROOM_CODE_LENGTH), unique=True)
    # None once every player has left. Rooms and players point at each other, so
    # this foreign key is checked at commit instead of after each statement:
    # a room and its first player can then be inserted in either order.
    host_id: Mapped[UUID | None] = mapped_column(
        ForeignKey(
            "players.id",
            name="rooms_host_id_fkey",
            use_alter=True,
            deferrable=True,
            initially="DEFERRED",
        )
    )
    # timezone=True stores the moment itself, so it reads back in UTC.
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PlayerTable(Base):
    __tablename__ = "players"
    # Two players in one room never share a place in the join order.
    __table_args__ = (UniqueConstraint("room_id", "join_number"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    room_id: Mapped[UUID] = mapped_column(ForeignKey("rooms.id"), index=True)
    nickname: Mapped[str] = mapped_column(String(NICKNAME_MAX_LENGTH))
    # 1 for the room's creator, 2 for the next player to join, and so on.
    join_number: Mapped[int]
    # Unique, so a token can be looked up straight from its hash.
    token_hash: Mapped[str] = mapped_column(String(TOKEN_HASH_LENGTH), unique=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # None while the player is still in the room.
    left_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SqlRoomRepository:
    """Keeps rooms in Postgres. Never commits: each request's transaction does."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, room: Room) -> None:
        raise NotImplementedError

    async def get_by_code(self, code: str, *, for_update: bool = False) -> Room | None:
        raise NotImplementedError

    async def save(self, room: Room) -> None:
        raise NotImplementedError
