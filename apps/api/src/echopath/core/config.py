from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# apps/api/src/echopath/core/config.py -> repository root
REPO_ROOT = Path(__file__).resolve().parents[5]


class Settings(BaseSettings):
    """Every setting comes from environment variables (or the root .env file)."""

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_env: Literal["development", "test", "production"] = "development"
    web_origin: str = "http://localhost:3000"

    secret_key: str = Field(min_length=32)
    access_token_minutes: int = 15
    refresh_token_days: int = 30

    database_url: str
    redis_url: str = "redis://localhost:6379/0"

    login_max_attempts: int = 10
    login_window_seconds: int = 900

    content_dir: Path = REPO_ROOT / "content"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @model_validator(mode="after")
    def _reject_example_secret_in_production(self) -> "Settings":
        if self.is_production and self.secret_key.startswith("change-me"):
            raise ValueError("SECRET_KEY must be set to a real secret in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # values come from the environment
