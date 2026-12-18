# wordrush

A word game for friends with a live chat in every room, built for learning Python, FastAPI, async and real-time backends. Keep changes small, and explain new Python, FastAPI or library concepts when you introduce them.

## Where things are written down

Work happens in separate sessions, one milestone each. Anything a later session needs goes in these files, never only in the chat.

- `docs/design.md`: the approved design. Change it only when the design changes.
- `docs/roadmap.md`: the milestones in order, each with "done when".
- `CONTEXT.md`: the domain vocabulary. Use these words in code and talk.
- `docs/decisions/NNNN-title.md`: one short record per significant decision.
- GitHub issues labelled `milestone`: progress, one per milestone.

## Session routine

1. Read `docs/roadmap.md`, `CONTEXT.md` and the milestone's issue with its comments. Read only the decisions and code the milestone touches.
2. Write a short plan for the milestone. Ask Andrei who writes which part (below). Agree both before writing code.
3. Build it test-first, following the workflow below.
4. In the same pull request, update `CONTEXT.md`, add decision records, and correct the roadmap if anything changed.
5. The pull request closes the issue. If the session stops before the milestone is done, comment on the issue with where it got to and what's next.

## Sharing the coding

Andrei writes some of the code himself. For each milestone or part of one:

- **Claude builds it**, test-first, explaining what's new.
- **Claude writes the tests, Andrei writes the code.** Write the failing tests in the order to make them pass, and explain what each asks for. Write stubs for everything the tests call, with real signatures and bodies that raise `NotImplementedError`, so the tests fail for the right reason and Pyright passes. Andrei may change a stub's design. When he asks for help, give hints first and a full solution only when he asks. Once the tests pass, review his code and suggest changes rather than making them.
- **Andrei writes it, Claude reviews.**

## Workflow

Andrei reviews changes locally in the IDE before they are committed. `main` is protected, so every change goes through a pull request. A milestone is built as a stack of branches, one per part, and only the top one is pushed (`docs/decisions/0006-stacked-branches.md`).

1. Plan the stack with the milestone: one branch per part, named `<milestone>/<n>-<part>` (for example `rooms/1-tables`, `rooms/2-domain-tests`, `rooms/3-domain`). Failing tests and the code that passes them are separate branches. Docs go on the last one.
2. Create the first branch from an up-to-date `main`, and each later one from the branch below it.
3. Run what CI runs: the commands in `.github/workflows/ci.yml`. Ruff and Pyright pass on every branch; pytest may fail only on a branch of failing tests.
4. Leave the changes uncommitted, summarise them, and wait for Andrei's approval. Edits made after approval need approval again. Once approved, commit and start the next branch.
5. To fix a lower branch, commit the fix there, then run `git rebase` from the top branch: `rebase.updateRefs` is on, so every branch above moves too.
6. When the top branch is done and green, push only it and open the pull request with `gh pr create`. Its description lists the stack and says `Closes #<issue>`.
7. Turn on auto-merge, which merges when CI is green: `gh pr merge --auto --squash`
8. If CI fails, fix it on the branch the problem belongs to and return to step 4. Once merged, switch to `main`, pull, and delete every branch of the stack.

- Andrei is the sole author of every commit and pull request. Commit with the configured Git identity, and end messages with the description itself, leaving out co-author and "Generated with" lines.

## Code

- Follow the FastAPI guide in `.claude/skills/fastapi`. It is a link into `.venv`, so run `uv sync` first if it is missing. Where it prefers SQLModel, this project uses SQLAlchemy directly (`docs/decisions/0001-stack.md`).
- Domain-driven design: each feature is a package under `app/` with `domain.py`, `application.py`, `infrastructure.py` and `api.py`, as in the todo app. `domain.py` imports only the standard library. Shared infrastructure lives in `app/database.py`, `app/redis.py` and `app/settings.py`.
- Async all the way: `async def` routes, dependencies and repositories, using `AsyncSession`. Never call blocking code inside `async def`.
- Domain code gets the time from a `Clock` (`app/clock/domain.py`), never from `datetime.now()`. Routes receive it as `ClockDep`, and tests control it with the `clock` fixture.
- Write the failing test first. Test use cases through HTTP (later WebSockets) with the `client` fixture; test domain rules with plain unit tests too. Tests run against the Postgres and Redis from `docker compose up -d`. Tables are emptied after each test that uses `client` (`docs/decisions/0003-clean-database-per-test.md`).
- Table classes inherit from `Base` in `app/database.py`. After changing one, run `uv run alembic revision --autogenerate -m "..."`, then read and correct the generated file: existing rows need values for new columns. Import new table modules in `migrations/env.py`.
- Each request is one transaction, committed in `app/database.py`, so repositories never commit.
- Declare dependency aliases with the `type` keyword (`type SessionDep = Annotated[...]`).
- Strict Pyright: where a library's own types are incomplete, use a targeted `# pyright: ignore[rule]` with a comment saying why.
