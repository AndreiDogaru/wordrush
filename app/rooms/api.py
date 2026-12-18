"""API layer: the HTTP routes for rooms, and how domain errors become responses."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from app.clock.api import ClockDep
from app.database import SessionDep
from app.rooms.application import NewPlayer, PlayerInRoom, RoomService
from app.rooms.domain import (
    NICKNAME_MAX_LENGTH,
    EmptyNicknameError,
    InvalidPlayerTokenError,
    NicknameTakenError,
    NicknameTooLongError,
    RoomFullError,
    RoomNotFoundError,
)
from app.rooms.infrastructure import SqlRoomRepository
from app.settings import Settings, SettingsDep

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
    try:
        return await service.authenticate(code, credentials.credentials)
    except (RoomNotFoundError, InvalidPlayerTokenError) as error:
        raise http_error(error) from error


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
    """Create a room with a new code. Its creator is the host."""
    try:
        new_player = await service.create(body.nickname)
    except (EmptyNicknameError, NicknameTooLongError) as error:
        raise http_error(error) from error
    return joined_room_response(new_player, settings)


@router.post("/{code}/players", status_code=status.HTTP_201_CREATED)
async def join_room(
    code: str, body: NicknameRequest, service: RoomServiceDep, settings: SettingsDep
) -> JoinedRoomResponse:
    """Join a room by its code."""
    try:
        new_player = await service.join(code, body.nickname)
    except (
        RoomNotFoundError,
        EmptyNicknameError,
        NicknameTooLongError,
        NicknameTakenError,
        RoomFullError,
    ) as error:
        raise http_error(error) from error
    return joined_room_response(new_player, settings)


# get_current_player reads {code}, which Ruff can't see through the dependency.
@router.get("/{code}")  # noqa: FAST003
async def get_room(current: CurrentPlayerDep, settings: SettingsDep) -> RoomResponse:
    """The room this player is in, with its present players in join order."""
    room = current.room
    return RoomResponse(
        code=room.code,
        link=room_link(settings, room.code),
        host_id=room.host_id,
        players=[
            PlayerResponse(id=player.id, nickname=player.nickname)
            for player in room.present_players
        ],
    )


@router.post("/{code}/leave", status_code=status.HTTP_204_NO_CONTENT)
async def leave_room(
    code: str, credentials: BearerDep, service: RoomServiceDep
) -> None:
    """The player with this token leaves the room, for good."""
    try:
        await service.leave(code, credentials.credentials)
    except (RoomNotFoundError, InvalidPlayerTokenError) as error:
        raise http_error(error) from error


def room_link(settings: Settings, code: str) -> str:
    """The address to share. Works whether or not PUBLIC_URL ends with a /."""
    return f"{str(settings.public_url).rstrip('/')}/r/{code}"


def joined_room_response(
    new_player: NewPlayer, settings: Settings
) -> JoinedRoomResponse:
    return JoinedRoomResponse(
        code=new_player.room.code,
        link=room_link(settings, new_player.room.code),
        player_id=new_player.player.id,
        player_token=new_player.token,
    )


def http_error(error: Exception) -> HTTPException:
    """The response for a domain error. Each route says which errors it expects."""
    match error:
        case EmptyNicknameError():
            return HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, "Nickname can't be empty"
            )
        case NicknameTooLongError():
            return HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                f"Nickname can't be longer than {NICKNAME_MAX_LENGTH} characters",
            )
        case NicknameTakenError():
            return HTTPException(status.HTTP_409_CONFLICT, "Nickname is taken")
        case RoomFullError():
            return HTTPException(status.HTTP_409_CONFLICT, "Room is full")
        case RoomNotFoundError():
            return HTTPException(status.HTTP_404_NOT_FOUND, "Room not found")
        case InvalidPlayerTokenError():
            return HTTPException(
                status.HTTP_401_UNAUTHORIZED,
                "Invalid player token",
                # Tells the client which kind of credentials to send, as 401 requires.
                headers={"WWW-Authenticate": "Bearer"},
            )
        case _:
            # A bug, not a player's mistake: let it surface as a 500.
            raise error
