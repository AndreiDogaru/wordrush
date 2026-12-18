"""HTTP tests for rooms, in the order to make them pass."""

import asyncio
import hashlib

from httpx2 import AsyncClient, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.conftest import TEST_DATABASE_URL


async def create_room(client: AsyncClient, nickname: str = "Ana") -> Response:
    return await client.post("/rooms", json={"nickname": nickname})


async def join_room(client: AsyncClient, code: str, nickname: str) -> Response:
    return await client.post(f"/rooms/{code}/players", json={"nickname": nickname})


async def get_room(client: AsyncClient, code: str, token: str) -> Response:
    return await client.get(f"/rooms/{code}", headers=bearer(token))


async def leave_room(client: AsyncClient, code: str, token: str) -> Response:
    return await client.post(f"/rooms/{code}/leave", headers=bearer(token))


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def nicknames(room: Response) -> list[str]:
    return [player["nickname"] for player in room.json()["players"]]


# Creating a room


async def test_creating_a_room_returns_its_code_link_and_a_player_token(
    client: AsyncClient,
) -> None:
    response = await create_room(client)

    assert response.status_code == 201
    body = response.json()
    assert len(body["code"]) == 10
    # PUBLIC_URL is http://test in tests (conftest.py).
    assert body["link"] == f"http://test/r/{body['code']}"
    assert len(body["player_token"]) >= 43
    assert body["player_id"]


async def test_the_creator_can_read_the_room_and_is_its_host(
    client: AsyncClient,
) -> None:
    created = (await create_room(client, " Ana ")).json()

    response = await get_room(client, created["code"], created["player_token"])

    assert response.status_code == 200
    assert response.json() == {
        "code": created["code"],
        "link": created["link"],
        "host_id": created["player_id"],
        "players": [{"id": created["player_id"], "nickname": "Ana"}],
    }


async def test_each_room_gets_its_own_code(client: AsyncClient) -> None:
    first = (await create_room(client)).json()
    second = (await create_room(client)).json()

    assert first["code"] != second["code"]


async def test_a_room_cant_be_created_with_an_empty_nickname(
    client: AsyncClient,
) -> None:
    response = await create_room(client, "   ")

    assert response.status_code == 422
    assert response.json() == {"detail": "Nickname can't be empty"}


async def test_a_room_cant_be_created_with_a_nickname_over_20_characters(
    client: AsyncClient,
) -> None:
    response = await create_room(client, "a" * 21)

    assert response.status_code == 422
    assert response.json() == {"detail": "Nickname can't be longer than 20 characters"}


# Joining a room


async def test_joining_returns_a_player_token_for_the_same_room(
    client: AsyncClient,
) -> None:
    created = (await create_room(client)).json()

    response = await join_room(client, created["code"], "Ben")

    assert response.status_code == 201
    joined = response.json()
    assert joined["code"] == created["code"]
    assert joined["link"] == created["link"]
    assert joined["player_token"] != created["player_token"]
    assert joined["player_id"] != created["player_id"]


async def test_a_joined_player_can_read_the_room_and_the_creator_stays_host(
    client: AsyncClient,
) -> None:
    created = (await create_room(client)).json()
    joined = (await join_room(client, created["code"], "Ben")).json()

    response = await get_room(client, created["code"], joined["player_token"])

    assert response.status_code == 200
    assert nicknames(response) == ["Ana", "Ben"]
    assert response.json()["host_id"] == created["player_id"]


async def test_joining_a_room_that_doesnt_exist_is_refused(
    client: AsyncClient,
) -> None:
    response = await join_room(client, "nosuchroom", "Ben")

    assert response.status_code == 404
    assert response.json() == {"detail": "Room not found"}


async def test_joining_with_a_nickname_already_in_the_room_is_refused(
    client: AsyncClient,
) -> None:
    code = (await create_room(client, "Ana")).json()["code"]

    response = await join_room(client, code, "  ANA ")

    assert response.status_code == 409
    assert response.json() == {"detail": "Nickname is taken"}


async def test_joining_with_an_empty_nickname_is_refused(client: AsyncClient) -> None:
    code = (await create_room(client)).json()["code"]

    response = await join_room(client, code, "")

    assert response.status_code == 422
    assert response.json() == {"detail": "Nickname can't be empty"}


async def test_joining_a_full_room_is_refused(client: AsyncClient) -> None:
    code = (await create_room(client, "player1")).json()["code"]
    for number in range(2, 9):
        assert (await join_room(client, code, f"player{number}")).status_code == 201

    response = await join_room(client, code, "player9")

    assert response.status_code == 409
    assert response.json() == {"detail": "Room is full"}


async def test_players_joining_at_the_same_time_never_overfill_the_room(
    client: AsyncClient,
) -> None:
    created = (await create_room(client, "host")).json()

    # Eight requests in flight at once, for seven free places.
    responses = await asyncio.gather(
        *(join_room(client, created["code"], f"player{n}") for n in range(8))
    )

    statuses = sorted(response.status_code for response in responses)
    assert statuses == [201] * 7 + [409]
    room = await get_room(client, created["code"], created["player_token"])
    assert len(room.json()["players"]) == 8


async def test_players_joining_at_the_same_time_cant_share_a_nickname(
    client: AsyncClient,
) -> None:
    code = (await create_room(client, "host")).json()["code"]

    responses = await asyncio.gather(
        *(join_room(client, code, "Ben") for _ in range(3))
    )

    assert sorted(response.status_code for response in responses) == [201, 409, 409]


# Reading a room


async def test_reading_a_room_without_a_token_is_refused(client: AsyncClient) -> None:
    code = (await create_room(client)).json()["code"]

    response = await client.get(f"/rooms/{code}")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_reading_a_room_with_a_wrong_token_is_refused(
    client: AsyncClient,
) -> None:
    code = (await create_room(client)).json()["code"]

    response = await get_room(client, code, "not-a-real-token")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {"detail": "Invalid player token"}


async def test_a_token_from_another_room_is_refused(client: AsyncClient) -> None:
    code = (await create_room(client, "Ana")).json()["code"]
    other_token = (await create_room(client, "Zed")).json()["player_token"]

    response = await get_room(client, code, other_token)

    assert response.status_code == 401


async def test_reading_a_room_that_doesnt_exist_is_refused(
    client: AsyncClient,
) -> None:
    token = (await create_room(client)).json()["player_token"]

    response = await get_room(client, "nosuchroom", token)

    assert response.status_code == 404
    assert response.json() == {"detail": "Room not found"}


# Leaving a room


async def test_a_player_who_leaves_is_no_longer_in_the_room(
    client: AsyncClient,
) -> None:
    created = (await create_room(client, "Ana")).json()
    joined = (await join_room(client, created["code"], "Ben")).json()

    response = await leave_room(client, created["code"], joined["player_token"])

    assert response.status_code == 204
    room = await get_room(client, created["code"], created["player_token"])
    assert nicknames(room) == ["Ana"]


async def test_when_the_host_leaves_the_next_player_to_join_becomes_host(
    client: AsyncClient,
) -> None:
    created = (await create_room(client, "Ana")).json()
    ben = (await join_room(client, created["code"], "Ben")).json()
    await join_room(client, created["code"], "Cat")

    await leave_room(client, created["code"], created["player_token"])

    room = await get_room(client, created["code"], ben["player_token"])
    assert room.json()["host_id"] == ben["player_id"]
    assert nicknames(room) == ["Ben", "Cat"]


async def test_a_player_who_left_cant_use_their_token_any_more(
    client: AsyncClient,
) -> None:
    created = (await create_room(client, "Ana")).json()
    ben = (await join_room(client, created["code"], "Ben")).json()
    await leave_room(client, created["code"], ben["player_token"])

    reading = await get_room(client, created["code"], ben["player_token"])
    leaving_again = await leave_room(client, created["code"], ben["player_token"])

    assert reading.status_code == 401
    assert leaving_again.status_code == 401


async def test_a_player_who_left_can_join_again_with_the_same_nickname(
    client: AsyncClient,
) -> None:
    created = (await create_room(client, "Ana")).json()
    ben = (await join_room(client, created["code"], "Ben")).json()
    await leave_room(client, created["code"], ben["player_token"])

    response = await join_room(client, created["code"], "Ben")

    assert response.status_code == 201
    room = await get_room(client, created["code"], response.json()["player_token"])
    assert nicknames(room) == ["Ana", "Ben"]


async def test_leaving_without_a_token_is_refused(client: AsyncClient) -> None:
    code = (await create_room(client)).json()["code"]

    response = await client.post(f"/rooms/{code}/leave")

    assert response.status_code == 401


async def test_leaving_a_room_that_doesnt_exist_is_refused(
    client: AsyncClient,
) -> None:
    token = (await create_room(client)).json()["player_token"]

    response = await leave_room(client, "nosuchroom", token)

    assert response.status_code == 404


# Storing tokens


async def test_only_a_hash_of_each_token_is_stored(client: AsyncClient) -> None:
    created = (await create_room(client, "Ana")).json()
    token = created["player_token"]

    rows = await fetch_all('SELECT * FROM "players"')

    [row] = rows
    assert row["token_hash"] == hashlib.sha256(token.encode()).hexdigest()
    assert token not in [str(value) for value in row.values()]


async def fetch_all(query: str) -> list[dict[str, object]]:
    """Read the test database directly, to see what the app really stored."""
    engine = create_async_engine(TEST_DATABASE_URL)
    try:
        async with engine.connect() as connection:
            result = await connection.execute(text(query))
            return [dict(row) for row in result.mappings()]
    finally:
        await engine.dispose()
