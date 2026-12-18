# 3. A clean database for each test

Date: 2026-12-18. Status: accepted.

## Context

Each test must start with an empty database. The todo app used a new SQLite file per test, which Postgres can't do cheaply.

## Decision

- Tests use a separate database, `wordrush_test`, created by `docker/postgres-init/` locally and by the service container in CI. Tests use Redis database 1; playing uses database 0.
- Migrations run once per test run.
- After each test that uses the `client` fixture, every table is emptied with one `TRUNCATE ... RESTART IDENTITY CASCADE`.

The alternatives were migrating a fresh database per test (slow) and running each test inside a transaction that is rolled back (doesn't work once the app commits its own transactions, or once several connections are involved).

## Consequences

- Fast while there are few tables. If it gets slow, revisit with a template database.
- A test that writes to the database without the `client` fixture must empty the tables itself.
- If the Postgres volume existed before `docker/postgres-init/` was added, `wordrush_test` must be created by hand, or the volume recreated with `docker compose down -v`.
