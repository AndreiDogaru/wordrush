# wordrush

A word game for friends, with a live chat in every room. Everyone gets the same letters and has a minute to find words.

A project for learning Python, FastAPI, async and real-time backends. See [the design](docs/design.md) and [the roadmap](docs/roadmap.md).

## Run it

You need [uv](https://docs.astral.sh/uv/) and Docker (for example [OrbStack](https://orbstack.dev/)).

```bash
uv sync
docker compose up -d
uv run alembic upgrade head
uv run fastapi dev
```

Then open http://127.0.0.1:8000/docs to see and try the routes. `docker compose up -d` starts Postgres and Redis in the background; `docker compose down` stops them, and keeps the data.

Settings come from environment variables or a `.env` file, and default to the Docker Compose services: `DATABASE_URL`, `REDIS_URL`, and `PUBLIC_URL`, the address players use to reach the app.

## Check it

With `docker compose up -d` running:

```bash
uv run ruff check
uv run ruff format
uv run pyright
uv run pytest
```

GitHub runs the same checks on every pull request and every push to `main`.
