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

    login_max_attempts: int = 10  # failed logins per email and IP
    login_ip_max_attempts: int = 50  # failed logins per IP, whatever the email
    login_window_seconds: int = 900
    # Proxies in front of the API that append to X-Forwarded-For (Render's, plus Vercel's when
    # the web proxies /api/v1). 0 = use the socket address, the right value without a proxy.
    trusted_proxy_hops: int = Field(default=0, ge=0, le=5)

    content_dir: Path = REPO_ROOT / "content"

    # Object storage (SeaweedFS in development, Cloudflare R2 in production). Without keys the
    # storage-backed features answer 503 instead of failing at startup.
    s3_endpoint_url: str = "http://localhost:9000"
    s3_bucket: str = "echopath-audio"
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_region: str = "auto"
    presign_seconds: int = Field(default=900, ge=60, le=900)  # security.mdc: <= 15 minutes

    # Recordings (ADR 0010). 0 days keeps them until the learner deletes them.
    audio_retention_days: int = Field(default=30, ge=0)
    audio_quota_mb: int = Field(default=500, ge=1)
    audio_max_mb: int = Field(default=10, ge=1)
    audio_max_seconds: int = Field(default=300, ge=1)
    avatar_max_kb: int = Field(default=512, ge=16)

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
