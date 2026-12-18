"""Unit tests for the rooms domain, in the order to make them pass."""

import string
from datetime import UTC, datetime, timedelta

import pytest

from app.rooms.domain import (
    MAX_PLAYERS,
    ROOM_CODE_ALPHABET,
    ROOM_CODE_LENGTH,
    EmptyNicknameError,
    NicknameTakenError,
    NicknameTooLongError,
    Player,
    PlayerNotInRoomError,
    Room,
    RoomFullError,
    clean_nickname,
    hash_token,
    new_player_token,
    new_room_code,
)

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
LATER = NOW + timedelta(minutes=5)


def make_room(*nicknames: str) -> Room:
    """A room created by the first nickname and joined by the rest, in order."""
    creator, *others = nicknames
    room = Room.create(
        code="abcdefghjk", nickname=creator, token_hash=f"hash-{creator}", now=NOW
    )
    for nickname in others:
        room.join(nickname, token_hash=f"hash-{nickname}", now=NOW)
    return room


def player_named(room: Room, nickname: str) -> Player:
    """The player who joined with this nickname, whether or not they left."""
    return next(player for player in room.players if player.nickname == nickname)


def present_nicknames(room: Room) -> list[str]:
    return [player.nickname for player in room.present_players]


# Room codes and player tokens


def test_a_room_code_has_the_right_length_and_characters() -> None:
    code = new_room_code()

    assert len(code) == ROOM_CODE_LENGTH
    assert set(code) <= set(ROOM_CODE_ALPHABET)


def test_the_room_code_alphabet_has_no_look_alikes() -> None:
    assert not set("0o1li") & set(ROOM_CODE_ALPHABET)


def test_room_codes_are_random() -> None:
    codes = {new_room_code() for _ in range(1000)}

    assert len(codes) == 1000


def test_player_tokens_are_long_random_and_safe_in_a_header() -> None:
    tokens = {new_player_token() for _ in range(1000)}

    assert len(tokens) == 1000
    for token in tokens:
        # 32 random bytes, written in base64 without padding, are 43 characters.
        assert len(token) >= 43
        assert set(token) <= set(string.ascii_letters + string.digits + "-_")


def test_a_token_hash_is_64_hex_characters_and_not_the_token() -> None:
    token = new_player_token()

    token_hash = hash_token(token)

    assert len(token_hash) == 64
    assert set(token_hash) <= set(string.hexdigits.lower())
    assert token not in token_hash


def test_the_same_token_always_has_the_same_hash() -> None:
    token = new_player_token()

    assert hash_token(token) == hash_token(token)


def test_different_tokens_have_different_hashes() -> None:
    assert hash_token(new_player_token()) != hash_token(new_player_token())


# Nicknames


def test_a_nickname_is_trimmed() -> None:
    assert clean_nickname("  Ana \t") == "Ana"


def test_a_nickname_keeps_its_case() -> None:
    assert clean_nickname("AnA") == "AnA"


@pytest.mark.parametrize("nickname", ["", "   ", "\t\n"])
def test_an_empty_nickname_is_refused(nickname: str) -> None:
    with pytest.raises(EmptyNicknameError):
        clean_nickname(nickname)


def test_a_nickname_of_20_characters_is_allowed() -> None:
    assert clean_nickname("a" * 20) == "a" * 20


def test_a_nickname_over_20_characters_is_refused() -> None:
    with pytest.raises(NicknameTooLongError):
        clean_nickname("a" * 21)


def test_a_nickname_is_measured_after_trimming() -> None:
    assert clean_nickname("  " + "a" * 20 + "  ") == "a" * 20


# Creating a room


def test_a_new_room_has_its_creator_as_its_only_player() -> None:
    room = Room.create(code="abcdefghjk", nickname="Ana", token_hash="h", now=NOW)

    assert room.code == "abcdefghjk"
    assert room.created_at == NOW
    assert present_nicknames(room) == ["Ana"]


def test_the_creator_is_the_first_to_join_and_the_host() -> None:
    room = Room.create(code="abcdefghjk", nickname="Ana", token_hash="h", now=NOW)

    [creator] = room.players
    assert creator.join_number == 1
    assert creator.token_hash == "h"
    assert creator.joined_at == NOW
    assert creator.has_left is False
    assert room.host_id == creator.id
    assert room.host == creator


def test_the_creators_nickname_is_trimmed() -> None:
    room = Room.create(code="abcdefghjk", nickname=" Ana ", token_hash="h", now=NOW)

    assert present_nicknames(room) == ["Ana"]


def test_a_room_cant_be_created_with_an_empty_nickname() -> None:
    with pytest.raises(EmptyNicknameError):
        Room.create(code="abcdefghjk", nickname=" ", token_hash="h", now=NOW)


# Joining a room


def test_joining_adds_a_player_next_in_the_join_order() -> None:
    room = make_room("Ana")

    player = room.join(" Ben ", token_hash="hash-Ben", now=LATER)

    assert player.nickname == "Ben"
    assert player.join_number == 2
    assert player.token_hash == "hash-Ben"
    assert player.joined_at == LATER
    assert present_nicknames(room) == ["Ana", "Ben"]


def test_joining_doesnt_change_the_host() -> None:
    room = make_room("Ana")

    room.join("Ben", token_hash="hash-Ben", now=NOW)

    assert room.host == player_named(room, "Ana")


@pytest.mark.parametrize("nickname", ["Ana", "ana", "  ANA  "])
def test_two_players_cant_share_a_nickname(nickname: str) -> None:
    room = make_room("Ana")

    with pytest.raises(NicknameTakenError):
        room.join(nickname, token_hash="h2", now=NOW)


def test_joining_with_an_empty_nickname_is_refused() -> None:
    room = make_room("Ana")

    with pytest.raises(EmptyNicknameError):
        room.join("", token_hash="h2", now=NOW)


def test_a_full_room_refuses_another_player() -> None:
    room = make_room(*(f"player{number}" for number in range(MAX_PLAYERS)))

    with pytest.raises(RoomFullError):
        room.join("late", token_hash="hash-late", now=NOW)
    assert len(room.present_players) == MAX_PLAYERS


# Leaving a room


def test_leaving_marks_the_player_as_left() -> None:
    room = make_room("Ana", "Ben")
    ben = player_named(room, "Ben")

    room.leave(ben.id, now=LATER)

    assert ben.has_left is True
    assert ben.left_at == LATER


def test_a_player_who_left_is_no_longer_present_but_is_remembered() -> None:
    room = make_room("Ana", "Ben", "Cat")

    room.leave(player_named(room, "Ben").id, now=LATER)

    assert present_nicknames(room) == ["Ana", "Cat"]
    assert [player.nickname for player in room.players] == ["Ana", "Ben", "Cat"]


def test_when_someone_else_leaves_the_host_stays() -> None:
    room = make_room("Ana", "Ben")

    room.leave(player_named(room, "Ben").id, now=LATER)

    assert room.host == player_named(room, "Ana")


def test_when_the_host_leaves_the_player_who_joined_next_becomes_host() -> None:
    room = make_room("Ana", "Ben", "Cat")

    room.leave(player_named(room, "Ana").id, now=LATER)

    assert room.host == player_named(room, "Ben")


def test_host_handover_skips_players_who_left() -> None:
    room = make_room("Ana", "Ben", "Cat")
    room.leave(player_named(room, "Ben").id, now=LATER)

    room.leave(player_named(room, "Ana").id, now=LATER)

    assert room.host == player_named(room, "Cat")


def test_when_the_last_player_leaves_the_room_has_no_host() -> None:
    room = make_room("Ana")

    room.leave(player_named(room, "Ana").id, now=LATER)

    assert room.host_id is None
    assert room.host is None
    assert room.present_players == []


def test_leaving_twice_is_refused() -> None:
    room = make_room("Ana", "Ben")
    ben = player_named(room, "Ben")
    room.leave(ben.id, now=NOW)

    with pytest.raises(PlayerNotInRoomError):
        room.leave(ben.id, now=LATER)
    assert ben.left_at == NOW


def test_a_player_from_another_room_cant_leave_this_one() -> None:
    room = make_room("Ana")
    stranger = player_named(make_room("Zed"), "Zed")

    with pytest.raises(PlayerNotInRoomError):
        room.leave(stranger.id, now=NOW)


# Joining after others left


def test_players_who_left_dont_count_towards_the_limit() -> None:
    room = make_room(*(f"player{number}" for number in range(MAX_PLAYERS)))
    room.leave(player_named(room, "player3").id, now=NOW)

    room.join("late", token_hash="hash-late", now=LATER)

    assert len(room.present_players) == MAX_PLAYERS


def test_the_nickname_of_a_player_who_left_can_be_used_again() -> None:
    room = make_room("Ana", "Ben")
    room.leave(player_named(room, "Ben").id, now=NOW)

    player = room.join("ben", token_hash="hash-ben-again", now=LATER)

    assert player.nickname == "ben"


def test_join_numbers_are_never_reused() -> None:
    room = make_room("Ana", "Ben", "Cat")
    room.leave(player_named(room, "Cat").id, now=NOW)

    player = room.join("Dan", token_hash="hash-Dan", now=LATER)

    assert player.join_number == 4


def test_joining_a_room_everyone_left_makes_you_host() -> None:
    room = make_room("Ana")
    room.leave(player_named(room, "Ana").id, now=NOW)

    player = room.join("Ben", token_hash="hash-Ben", now=LATER)

    assert room.host == player
