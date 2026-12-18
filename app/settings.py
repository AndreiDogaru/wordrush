"""Settings that differ per machine, read from the environment or a .env file."""

from typing import Annotated

from fastapi import Depends
from pydantic import HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # The defaults match docker-compose.yml, so local development needs no .env file.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://wordrush:wordrush@localhost:5432/wordrush"
    redis_url: str = "redis://localhost:6379/0"
    # Where players reach the app: room links start with this. On the same Wi-Fi it's
    # the Mac's network address; through a tunnel, the tunnel's https:// address.
    public_url: HttpUrl = HttpUrl("http://localhost:8000")


def get_settings() -> Settings:
    return Settings()


# "lifespan" reads them once at startup, so a bad value stops the app from starting.
type SettingsDep = Annotated[Settings, Depends(get_settings, scope="lifespan")]
