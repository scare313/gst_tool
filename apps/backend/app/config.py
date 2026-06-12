"""Application configuration.

Settings are read from environment variables (and a local .env file in
development). No secrets are committed; see .env.example for the contract.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Runtime
    environment: Literal["development", "test", "staging", "production"] = "development"
    app_name: str = "gst-backend"
    log_level: str = "INFO"

    # Database (async driver). Example:
    # postgresql+asyncpg://gst:gst@localhost:5432/gst
    database_url: str = Field(
        default="postgresql+asyncpg://gst:gst@localhost:5432/gst",
    )

    # CORS — comma-separated origins for the frontend during development.
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    # File upload limits
    max_upload_bytes: int = 52_428_800  # 50 MB

    # Local object storage root (dev only; production uses S3)
    storage_local_root: str = "/tmp/gst_uploads"  # noqa: S108

    # Seller state code (Maharashtra) — seeded reference data
    seller_state_code: str = "27"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
