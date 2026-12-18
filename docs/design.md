# wordrush: design

*A word game for friends: everyone gets the same letters and has a minute to find words, with a live chat in every room. A project for learning Python, FastAPI, async and real-time backends.*

Status: approved, 2026-12-18. Written in the planning session; implementation happens in later sessions, one milestone each.

## Why

wordrush is Andrei's second Python and FastAPI project, after [todo-app](../../todo-app). The todo app already covers sync FastAPI, SQLModel with SQLite, Alembic, JWT auth with rotating refresh tokens, per-user ownership, layered domain-driven design, strict Pyright, test-first development through HTTP routes, and CI.

This project exists to learn what the todo app never touched, in something fun to play with friends:

- `async` all the way down
- real-time updates over WebSockets, across more than one API process (Redis pub/sub)
- live messaging: a chat with history, rate limiting, and safe display of what people type
- work that happens outside a request: a worker that ends rounds on time
- game rules modelled as a domain with a clear state machine
- many players acting at the same moment, and deadlines enforced by the server
- sending each player only what they're allowed to see
- Postgres instead of SQLite

Success: each item above is built, tested and understood, and Andrei can play a game with friends on his machine. Two browser windows count as friends during development.

## The game

1. **A room.** Someone opens the app, picks a nickname and creates a room. They're its host and get a link with a short room code. Friends open the link, pick a nickname and join. No sign-up. A room holds 2 to 8 players.
2. **Starting.** The host starts the game once at least 2 players are in. Nobody can join a game in progress.
3. **A round.** Everyone sees the same 9 letters. For 60 seconds, players type words. Each word must:
   - be at least 3 letters long,
   - use each shown letter at most as many times as it appears,
   - be in the word list,
   - not be one the player already found this round.

   The player sees at once whether a word was accepted, and why not if it wasn't. Other players see only that someone found a word and how long it was ("Ana found a 7-letter word"), never the word itself.
4. **End of the round.** At 60 seconds the round closes, whether or not anyone is connected. Then everyone sees every player's words and the round's scores for 10 seconds before the next round starts.
5. **Scoring.** A word scores its length minus 2 (3 letters: 1 point, 9 letters: 7 points). A word that only one player found scores double.
6. **End of the game.** After 5 rounds, the final scores are shown, and the host can start a new game in the same room.

**Chat:** every room has a live chat, open to its players at all times: in the lobby, during rounds and between games.

- Messages are plain text, up to 500 characters, shown with the sender's nickname and time.
- The chat also shows room events as system lines: someone joined or left, the host changed, a game started or ended.
- Joining or reconnecting shows the last 50 messages, so a player who reloads doesn't lose the conversation.
- A player can send at most 5 messages in any 10 seconds; more are refused with a message saying why. The limit holds across API processes. *(Planning call: numbers can be tuned.)*
- Players who left can't send messages, and nobody outside the room can read them.
- Nothing stops players typing words into the chat during a round. They're friends.

**Letters:** each round's letters are a shuffled 9-letter word from the word list, so at least one word uses all nine.

**Disconnecting and leaving** are different. *(Planning call.)*

- **Disconnecting** (reloading, closing the tab, losing the connection) keeps the player's place. Coming back puts them where they were, with their words and score.
- **Leaving** is a deliberate action and is final for the current game: the player keeps their score in it and the game goes on without them. They can join the room again once that game is over.
- **The host role** passes to the player who joined next when the host leaves, or when the host has been disconnected for 2 minutes, so a room is never stuck without someone who can start a game.
- **Counting players:** everyone who hasn't left counts toward the 8-player limit. Starting a game needs at least 2 connected players.
- A game with nobody connected still runs its rounds out on time.

**Players** are identified by a random token the server gives them when they join a room, which the browser keeps. A token belongs to one player in one room, so a browser in two rooms holds two tokens. The server stores only a hash of it, as the todo app does for refresh tokens. *(Planning call: the simplest model. The optional accounts milestone can link players to an account later.)*

The rules are original to this project. The game is in English only.

**Playing with friends:** the app is written as if it were deployed, so nothing in the code limits who can join. How friends reach Andrei's Mac is a choice made when running it, not in code:

- **On the same Wi-Fi:** the servers listen on the local network, and friends open links with the Mac's network address.
- **From anywhere:** a free tunnel (such as Cloudflare's quick tunnels) gives the Mac a temporary public `https://` address while the game runs.

For both to work, and for the app to run unchanged on any host later:

- its public address is a setting, and room links are built from it, never from `localhost`;
- it works over HTTPS: the frontend derives `ws://` or `wss://` from the page's own address;
- room codes are long and random enough that nobody can guess them;
- every page works on a phone screen.

The README explains both ways of playing.

## Goals

- Friends create and join rooms by link and play complete 5-round games in the browser, with live updates.
- Players in a room chat live, before, during and after games.
- The server decides everything: whether a word is valid, the clock, and scores. The browser only displays.
- Rounds end on time, even if every player has disconnected or an API process restarts.
- Players can reload or reconnect at any point without losing their place.
- Work is split into milestones that each fit one Claude Code session, with everything a session needs written down in the repo.

## Non-goals

- Deployment or hosting. Everything runs on Andrei's Mac with Docker Compose. The app must still be deployable unchanged, so deploying later is setup work only.
- Accounts, at least until the optional last milestone.
- Matchmaking with strangers, public lobbies, teams.
- Chat moderation beyond the rate limit: no editing, deleting, reporting, private messages, emoji reactions or images.
- Spectators, or joining a game in progress.
- Languages other than English.
- Anti-cheat beyond the server checking everything (nothing stops a player using a word-finder in another tab).

## Anti-goals

These would make it a failure even if it works:

- **Spending money.** Everything is free: a public GitHub repo, local Docker containers, an openly licensed word list.
- **Trusting the browser,** or leaking another player's words before the round ends.
- **Showing chat messages or nicknames as HTML,** which would let one player run code in everyone else's browser.
- **Tests that wait in real time.** Time is injected, so tests move the clock instead of sleeping.
- **Sessions that depend on chat history.** Anything a later session needs is in the repo or on its GitHub issue.
- **Copying an existing commercial game's** name, look or exact rules.

## Constraints

- Free, as above. A public GitHub repo, so CI minutes are unlimited and `main` can be protected on a free personal account.
- Python 3.13 or later, managed with uv. Same quality bar as the todo app: Ruff (same rule selection), strict Pyright, pytest, GitHub Actions CI with actions pinned to commits.
- Same workflow as the todo app: a branch per change, CI's checks run locally, changes left uncommitted until Andrei has reviewed them in the IDE, then a pull request with auto-merge. Andrei is the sole author: no co-author or "Generated with" lines.
- Each session explains new Python, FastAPI or library concepts as it introduces them.
- Andrei writes some of the code himself, against tests written for him (see Sharing the coding).
- Docker runs through OrbStack, which is already installed.

## Approaches considered

### The game

1. **Simultaneous word rounds** (picked). Covers deadlines, a background worker, many players acting at once, and hidden information, with a simple UI and no art.
2. **A turn-based board game.** The simplest rules and real-time setup, but only one player acts at a time and there's nothing time-based.
3. **A card game with hidden hands.** Strong on per-player views, but many more rules to model.

### Rooms

1. **Friends create rooms and share a link** (picked).
2. **The server groups players from a lobby.** Teaches matchmaking, but Andrei wants to play with friends.
3. **Teams within one game.** More complicated rules for little extra learning.

### Where shared memory lives

1. **Files in the repo plus GitHub issues** (picked). Lasting knowledge lives in versioned files that go through review like code. Progress lives in issues, one per milestone, so a half-finished session can leave a note that survives without being merged.
2. **Claude Code's own memory.** Automatic, but it lives on one Mac outside the repo, isn't reviewed, and isn't tied to the code.
3. **One handoff file** rewritten by each session. It grows into a log nobody reads, and mixes lasting knowledge with status.

### How sessions run

1. **One session per milestone, one after another** (picked). Andrei reviews one change at a time.
2. **Parallel sessions in separate worktrees.** Faster, but more to review at once and harder to keep apart.

## How sessions share memory

| File | What it holds | Who updates it |
|---|---|---|
| `CLAUDE.md` | How we work, code conventions, and the session routine below. Kept short, since every session loads it. | Any session that changes a convention |
| `CONTEXT.md` | The domain vocabulary (Room, Player, Host, Game, Round, Submission...), one or two lines each, so every session uses the same words in code and talk. | Any session that adds or changes a term |
| `docs/design.md` | This document. | Only when the design itself changes |
| `docs/roadmap.md` | The milestones in order, each with a "done when" line and a link to its issue. | The planning session; later ones only if the plan changes |
| `docs/decisions/NNNN-title.md` | One short record per significant decision: context, decision, consequences. One file each, so they never conflict. | The session that makes the decision |

Progress lives in GitHub issues, one per milestone, labelled `milestone`.

**Session routine** (written into `CLAUDE.md`):

1. Start: read `docs/roadmap.md`, `CONTEXT.md` and the milestone's issue, including its comments. Read only the decisions and code the milestone touches.
2. Write a short plan for the milestone, ask Andrei who writes which part (see Sharing the coding), and agree both before writing code.
3. Build it test-first, following the workflow above.
4. In the same pull request, update `CONTEXT.md`, add decision records, and correct the roadmap if anything changed.
5. The pull request closes the issue. If the session stops before the milestone is done, it comments on the issue with where it got to and what's next.

Andrei starts each session in the wordrush folder with something like "next milestone".

## Sharing the coding

Andrei wants to write some of the code himself. Each milestone, or part of one, is done in one of three ways, chosen at the start of the session:

- **Claude builds it**, test-first, and explains what's new.
- **Claude writes the tests, Andrei writes the code.**
  - Claude writes the failing tests, in the order Andrei should make them pass, and explains what each one asks for.
  - Claude also writes the stubs the tests call: the classes, functions, routes and their signatures, with bodies that raise `NotImplementedError`. So the tests run, fail for the right reason, and Pyright passes. Andrei can change the design of a stub if he has a better idea.
  - Andrei writes the code until every test passes. He may do this in a later session or on his own. The issue comment says where things stand.
  - When asked for help, Claude gives hints first and full solutions only when Andrei asks for them.
  - Once the tests pass, Claude reviews Andrei's code: correctness, idiomatic Python, anything the tests missed. Claude suggests changes rather than making them.
- **Andrei writes it all, Claude reviews.**

Tests written for Andrei follow the project's normal style (through HTTP and WebSockets, plus unit tests for the domain), one behaviour per test, with names that read as the rule they check.

**Who sets this up:** the planning session, once this design is approved, writes `docs/roadmap.md` with each milestone's "done when" line, creates the local repo, and, with Andrei's go-ahead, the public GitHub repo and one issue per milestone. Milestone 1 then starts from an existing repo containing this design and the roadmap.

## Technical decisions

Made in planning; a milestone session may revisit one with a decision record.

- **FastAPI with async routes and WebSockets.** One WebSocket per player per room, carrying both chat and game messages. The server sends room-wide messages (a chat message, someone joined, someone found a 7-letter word, the round ended) and private ones (your word was accepted or rejected, and why; your chat message was refused).
- **Chat** messages are stored in Postgres, for history. The rate limit is counted in Redis, so it holds across API processes.
- **Redis pub/sub** carries room messages between API processes, so it works with more than one process. Development runs two processes at least once to prove it.
- **Postgres** stores rooms, players, games, rounds and submissions, so a reconnecting player or a restarted process can rebuild the state. **SQLAlchemy 2.0's async API with asyncpg** directly, not SQLModel, whose async support is thin. **Alembic** with an async environment.
- **ARQ**, on Redis, for the worker. Starting a round schedules a job for its deadline that closes it and, after the 10-second pause, starts the next. The domain also refuses any submission after the deadline by the server's clock, so a late job never lets a late word in.
- **Time is injected:** the domain asks a `Clock` protocol for the time, and tests use a fake clock.
- **The word list** is a public-domain or openly licensed English list kept in the repo and loaded into memory at startup. Milestone 3 picks it and records its source and licence in a decision record.
- **Domain classes** are plain dataclasses importing only the standard library, with tables and mapping in the infrastructure layer, as in the todo app. The round rules and scoring are pure functions or methods with thorough unit tests, as well as tests through HTTP and WebSockets.
- **Tests** run against a real Postgres and Redis, never SQLite. Each test gets a clean database. CI runs Postgres and Redis as service containers.
- **Docker Compose** runs Postgres and Redis. The API and worker run with uv on the Mac during development.
- **Frontend:** React, Vite and TypeScript, like the todo app's.

## Milestones

Each fits one session. The roadmap will hold the "done when" lines.

1. **Skeleton:** repo, uv, tooling, CI with Postgres and Redis; async FastAPI with a health route; async SQLAlchemy and Alembic; Docker Compose; the test setup with a fake clock; `CLAUDE.md`, `CONTEXT.md`, the decisions folder.
2. **Rooms:** create a room, join by code with a nickname, player tokens, the host, leaving, host handover. HTTP only.
3. **Round rules:** the domain on its own: letters, checking words, scoring, the round and game state machine; the word list.
4. **Room chat:** the first WebSocket feature, because its messages are the simplest: connecting with a player token, Redis pub/sub, sending and receiving messages, history, the rate limit, system lines for room events.
5. **Live play:** starting a game and submitting words over the same WebSocket, private and room-wide game messages.
6. **Round timers:** the worker closes rounds and starts the next one on time; late submissions are refused.
7. **Scoring and game end:** round results, unique-word doubling, final scores, starting a new game.
8. **Reconnecting:** rebuilding a player's view (game and chat) after a reload or a dropped connection.
9. **Frontend:** the React app: create and join, the lobby, the round screen with a countdown, results, and the chat beside them. Works on phones. Done includes playing a game from a second device on the same Wi-Fi and from one through a quick tunnel, and README instructions for both. May split into two sessions if too big.
10. **Optional, accounts and history:** sign-up and login adapted from the todo app, and a page of past games.

Milestones 3 and 7 are pure domain logic, the best fit for Andrei writing the code against tests written for him (see below).

## Left to the builder

- Exact routes, WebSocket message formats and status codes, following the todo app's style.
- Table design and indexes.
- Test fixtures and how each test gets a clean database.
- Which word list, within the licensing rule.
- Room code format (within the rule that codes can't be guessed), and when abandoned rooms are cleaned up.
- Frontend look and structure.
