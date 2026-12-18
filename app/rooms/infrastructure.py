"""Infrastructure layer: how rooms and players are stored in Postgres."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.rooms.domain import NICKNAME_MAX_LENGTH, ROOM_CODE_LENGTH, Player, Room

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
        # The tables have no relationship() between them, so SQLAlchemy doesn't know
        # rooms must be inserted before the players that point at them. flush sends
        # the room's INSERT now, without committing.
        self._session.add(_to_room_row(room))
        await self._session.flush()
        # host_id already points at a player inserted only now: that foreign key is
        # checked at commit instead (see RoomTable.host_id).
        self._session.add_all(_to_player_row(room, player) for player in room.players)

    async def get_by_code(self, code: str, *, for_update: bool = False) -> Room | None:
        statement = select(RoomTable).where(RoomTable.code == code)
        if for_update:
            # SELECT ... FOR UPDATE: another request asking for this room with
            # for_update waits here until this request's transaction ends.
            statement = statement.with_for_update()
        room_row = await self._session.scalar(statement)
        if room_row is None:
            return None
        player_rows = await self._session.scalars(
            select(PlayerTable)
            .where(PlayerTable.room_id == room_row.id)
            .order_by(PlayerTable.join_number)
        )
        return Room(
            id=room_row.id,
            code=room_row.code,
            created_at=room_row.created_at,
            host_id=room_row.host_id,
            players=[_to_player(row) for row in player_rows],
        )

    async def save(self, room: Room) -> None:
        # merge inserts a row whose id is new and updates one that exists. The rows
        # get_by_code loaded are still in this session, so it finds those without
        # asking Postgres again.
        await self._session.merge(_to_room_row(room))
        for player in room.players:
            await self._session.merge(_to_player_row(room, player))


def _to_room_row(room: Room) -> RoomTable:
    return RoomTable(
        id=room.id, code=room.code, host_id=room.host_id, created_at=room.created_at
    )


def _to_player_row(room: Room, player: Player) -> PlayerTable:
    return PlayerTable(
        id=player.id,
        room_id=room.id,
        nickname=player.nickname,
        join_number=player.join_number,
        token_hash=player.token_hash,
        joined_at=player.joined_at,
        left_at=player.left_at,
    )


def _to_player(row: PlayerTable) -> Player:
    return Player(
        id=row.id,
        nickname=row.nickname,
        join_number=row.join_number,
        token_hash=row.token_hash,
        joined_at=row.joined_at,
        left_at=row.left_at,
    )
