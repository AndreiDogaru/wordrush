# Roadmap

The milestones from [design.md](design.md), in order. Each fits one Claude Code session and ends in one pull request that closes its GitHub issue. A milestone's detailed plan is written at the start of its own session, from this page and the design.

Milestone N is [issue #N](https://github.com/AndreiDogaru/wordrush/issues?q=label%3Amilestone): milestone 3 is issue #3. Progress lives in the issues, not here. Change this page only when the plan itself changes.

**Suggested split** says who might write the code (see "Sharing the coding" in the design). Andrei decides at the start of each session.

---

## 1. Skeleton

The project's foundations, with no game features yet.

**Done when:**
- `docker compose up -d` starts Postgres and Redis.
- `uv run fastapi dev` serves `GET /health`, which answers 200 and reports whether Postgres and Redis are reachable.
- Async SQLAlchemy with asyncpg is set up, and `uv run alembic upgrade head` runs against the async engine (an empty first migration is fine).
- Settings come from the environment or `.env` with pydantic-settings, including the app's public address (used later for room links).
- The test setup gives each test a clean Postgres database and a fake clock, and at least one test goes through HTTP to the database.
- CI runs `ruff check`, `ruff format --check`, strict `pyright` and `pytest`, with Postgres and Redis as service containers, and is green on a pull request.
- `CLAUDE.md` gains the code conventions, `CONTEXT.md` exists, and `docs/decisions/0001-*.md` records the stack chosen in the design.
- The README says how to run and check the project.

**Suggested split:** Claude builds it. It's mostly setup.

## 2. Rooms

Creating and joining rooms over HTTP.

**Done when:**
- Creating a room with a nickname returns the room code, a link built from the public address setting, and a player token. The creator is the host.
- Room codes are random and long enough that nobody can guess them.
- Joining by code with a nickname returns a player token. Joining fails clearly when the room has 8 players who haven't left, or the code doesn't exist.
- Two players in one room can't have the same nickname, ignoring case and surrounding spaces. Empty nicknames are refused.
- A player can read the room's state (players, host) with their token. Without a valid token for that room, the answer is 401 or 404.
- Leaving is final for the current game (once games exist): the player's token stops working, and coming back means joining again as a new player. When the host leaves, the player who joined next becomes host.
- Only a hash of each token is stored.

**Suggested split:** Claude writes the tests, Andrei writes the code. It's close to what the todo app taught, now async.

## 3. Round rules

The game's rules as pure domain code, with no HTTP, database or WebSockets.

**Done when:**
- A round's letters are a shuffled 9-letter word from the word list. The randomness can be injected, so tests are repeatable.
- Checking a word gives accepted, or a specific reason: too short (under 3 letters), uses a letter more times than shown, not in the word list, or already found by this player this round.
- Words are compared ignoring case and surrounding spaces.
- A round knows its deadline (60 seconds after it starts) and refuses words at or after it, by the injected clock.
- A game runs 5 rounds with a 10-second pause between them, as a state machine with clear states and moves. Invalid moves raise domain errors.
- The word list is chosen, kept in the repo, loaded once at startup, and its source and licence are recorded in a decision record.

**Suggested split:** Claude writes the tests and stubs, Andrei writes the code. This is pure logic, the best fit.

## 4. Room chat

The first WebSocket feature.

**Done when:**
- A player connects to their room's WebSocket with their token. Anyone without a valid token for that room is refused.
- A chat message reaches every connected player in the room, including players connected to a second API process (Redis pub/sub). A test covers two processes, and it has been tried by hand.
- On connecting, a player receives the last 50 messages.
- Messages are trimmed. Empty ones, and ones over 500 characters, are refused with a reason.
- A player sending more than 5 messages in 10 seconds gets a refusal, counted in Redis.
- Players who left can't send messages.
- Joins, leaves and host changes appear in the chat as system lines.

**Suggested split:** Claude builds it and explains WebSockets and pub/sub as it goes.

## 5. Live play

Playing a round over the same WebSocket.

**Done when:**
- The host can start a game when at least 2 players are connected. Anyone else trying gets a refusal.
- Starting sends every player the round's letters and deadline.
- Submitting a word sends the player a private accepted or rejected answer, with the reason, using milestone 3's rules.
- When a word is accepted, everyone else learns who found a word and how long it was, never the word.
- Submissions are stored, and a player connected in two tabs at once sees the same results in both.
- Nobody can join the room while a game is in progress.
- The chat shows a system line when a game starts.

**Suggested split:** Claude writes the tests, Andrei writes the code, or Claude builds it.

## 6. Round timers

Rounds end on time, with no player needed.

**Done when:**
- An ARQ worker runs from Docker Compose's Redis, started with one documented command.
- Starting a round schedules a job at its deadline that closes it. After the 10-second pause, the next round starts, and after round 5 the game ends.
- A word arriving after the deadline is refused even if the closing job runs late. A test covers a submission exactly at the deadline.
- A game with nobody connected still runs to the end.
- Restarting the worker or an API process during a game doesn't lose a deadline.

**Suggested split:** Claude builds it.

## 7. Scoring and game end

**Done when:**
- A word scores its length minus 2. A word only one player found that round scores double. Both are pure domain functions with unit tests.
- When a round closes, everyone receives every player's words and the round's scores, which stay on screen for the 10-second pause.
- After round 5, everyone receives the final scores, and the host can start a new game in the same room.
- Players who left keep their scores in the results.
- The chat shows a system line when a game ends.

**Suggested split:** Claude writes the tests and stubs, Andrei writes the code.

## 8. Reconnecting

**Done when:**
- Reconnecting with a token restores the player's whole view: players, host, connection states, the current round's letters, their own words, time left, scores, and the last 50 chat messages.
- Other players see who is connected and who isn't.
- A host disconnected for 2 minutes passes the host role to the player who joined next, by the injected clock.
- Starting a game counts only connected players.

**Suggested split:** Claude builds it.

## 9. Frontend

The React, Vite and TypeScript app.

**Done when:**
- Screens: create or join a room, the lobby, a round with its letters and countdown, round results, final scores, with the chat alongside on every screen.
- Every screen works on a phone.
- The app derives `ws://` or `wss://` from the page's own address and never assumes `localhost`.
- Chat messages and nicknames are always shown as text, never as HTML.
- A whole game has been played from a second device on the same Wi-Fi, and from one through a quick tunnel. The README explains both.

**Suggested split:** open. May split into two sessions (lobby and chat, then the game screens).

## 10. Optional: accounts and history

**Done when:**
- Sign-up, login, refresh and logout are adapted from the todo app and made async.
- A signed-in player's games are linked to their account, and a page lists their past games and scores.
- Playing as a guest works exactly as before.

**Suggested split:** Andrei writes it and Claude reviews. He has built this before.
