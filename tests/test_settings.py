import pytest

from app.settings import Settings


def test_settings_default_to_the_docker_compose_services(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for variable in ("DATABASE_URL", "REDIS_URL", "PUBLIC_URL"):
        monkeypatch.delenv(variable, raising=False)

    settings = Settings(_env_file=None)  # pyright: ignore[reportCallIssue]

    assert settings.database_url == (
        "postgresql+asyncpg://wordrush:wordrush@localhost:5432/wordrush"
    )
    assert settings.redis_url == "redis://localhost:6379/0"
    assert str(settings.public_url) == "http://localhost:8000/"


def test_public_url_comes_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PUBLIC_URL", "https://random-words.trycloudflare.com")

    settings = Settings(_env_file=None)  # pyright: ignore[reportCallIssue]

    assert str(settings.public_url) == "https://random-words.trycloudflare.com/"
