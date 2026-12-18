# 5. Lock the room's row when changing a room

Date: 2026-12-18. Status: accepted.

## Context

The 8-player limit, unique nicknames and join numbers are checked in Python, against the room as it was loaded. Two requests joining the same room at the same time would both see 7 players, or both pick join number 8, and both insert.

## Decision

- **Every use case that changes a room loads it with `get_by_code(code, for_update=True)`**, which adds `SELECT ... FOR UPDATE` on the `rooms` row. A second request for the same room waits there until the first one's transaction commits, then reads the room as the first one left it.
- **Only the room's row is locked**, not its players' rows. The room row acts as a gate: it works because every writer asks for it first.
- **Repositories never commit.** The lock lasts until `get_session` in `app/database.py` commits at the end of the request, so committing early would release it too soon.
- **Database constraints are the backstop:** `(room_id, join_number)` is unique, so a missed lock fails loudly instead of corrupting a room. Nicknames have no database constraint, because one would have to match Python's `casefold` exactly.
- **Two foreign keys point in opposite directions.** Rooms point at their host, and players at their room. `rooms.host_id` is `DEFERRABLE INITIALLY DEFERRED`, so it's checked at commit, and a room and its first player can be saved in one transaction.

## Consequences

- Requests for one room run one at a time. Different rooms never wait for each other.
- Tests fire simultaneous joins with `asyncio.gather` and check the outcome. Taking the lock away makes them fail.
- Milestone 5 and later must load the room with `for_update=True` in any use case that changes it.
