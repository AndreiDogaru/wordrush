"""API layer: the HTTP routes for rooms, and how domain errors become responses."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from app.clock.api import ClockDep
from app.database import SessionDep
from app.rooms.application import PlayerInRoom, RoomService
from app.rooms.infrastructure import SqlRoomRepository
from app.settings import SettingsDep

router = APIRouter(prefix="/rooms", tags=["rooms"])


def get_room_service(session: SessionDep, clock: ClockDep) -> RoomService:
    return RoomService(SqlRoomRepository(session), clock)


type RoomServiceDep = Annotated[RoomService, Depends(get_room_service)]

# Reads "Authorization: Bearer <token>". A missing or malformed header is refused
# with 401 before any of our code runs.
bearer = HTTPBearer()

type BearerDep = Annotated[HTTPAuthorizationCredentials, Depends(bearer)]


async def get_current_player(
    code: str, credentials: BearerDep, service: RoomServiceDep
) -> PlayerInRoom:
    """The player whose token is in the request, in the room named by the path.

    Answers 404 when the room doesn't exist, and 401 when the token isn't valid for
    a player in it who hasn't left.
    """
    raise NotImplementedError


type CurrentPlayerDep = Annotated[PlayerInRoom, Depends(get_current_player)]


class NicknameRequest(BaseModel):
    nickname: str


class JoinedRoomResponse(BaseModel):
    """What a player gets back once, on creating or joining a room."""

    code: str
    # The address to share: PUBLIC_URL followed by /r/<code>.
    link: str
    player_id: UUID
    player_token: str


class PlayerResponse(BaseModel):
    id: UUID
    nickname: str


class RoomResponse(BaseModel):
    code: str
    link: str
    host_id: UUID | None
    # Players who haven't left, in join order.
    players: list[PlayerResponse]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_room(
    body: NicknameRequest, service: RoomServiceDep, settings: SettingsDep
) -> JoinedRoomResponse:
    raise NotImplementedError


@router.post("/{code}/players", status_code=status.HTTP_201_CREATED)
async def join_room(
    code: str, body: NicknameRequest, service: RoomServiceDep, settings: SettingsDep
) -> JoinedRoomResponse:
    raise NotImplementedError


# get_current_player reads {code}, which Ruff can't see through the dependency.
@router.get("/{code}")  # noqa: FAST003
async def get_room(current: CurrentPlayerDep, settings: SettingsDep) -> RoomResponse:
    raise NotImplementedError


@router.post("/{code}/leave", status_code=status.HTTP_204_NO_CONTENT)
async def leave_room(
    code: str, credentials: BearerDep, service: RoomServiceDep
) -> None:
    raise NotImplementedError
