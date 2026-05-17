from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and optional `.env` file."""

    model_config = SettingsConfigDict(
        env_prefix="VALIDATION_",
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
        case_sensitive=False,
    )

    # --- HTTP server ---
    host: str = Field(default="0.0.0.0", description="Bind host for uvicorn")
    port: int = Field(default=8080, ge=1, le=65535, description="Bind port for uvicorn")
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_json: bool = Field(default=False, description="Emit structured JSON logs")

    # --- Profile registry ---
    registry_path: Path = Field(
        default_factory=lambda: Path(__file__).resolve().parent.parent / "registry",
        description="Directory or s3:// URI containing <profile_id>.json files",
    )
    profile_metadata_key: str = Field(
        default="profile",
        description="Commit metadata key that selects the validation profile",
    )
    registry_api_key: SecretStr | None = Field(
        default=None,
        description="If set, required via X-Registry-Api-Key for profile registration",
    )

    # --- lakeFS API (for listing/presigning objects during validation) ---
    lakefs_host: str = Field(
        default="http://localhost:8000",
        validation_alias=AliasChoices("lakefs_host", "VALIDATION_LAKEFS_HOST", "LAKEFS_HOST"),
    )
    lakefs_access_key_id: str = Field(
        default="",
        validation_alias=AliasChoices(
            "lakefs_access_key_id",
            "VALIDATION_LAKEFS_ACCESS_KEY_ID",
            "LAKEFS_ACCESS_KEY_ID",
            "LAKEFS_USERNAME",
        ),
    )
    lakefs_secret_access_key: SecretStr = Field(
        default=SecretStr(""),
        validation_alias=AliasChoices(
            "lakefs_secret_access_key",
            "VALIDATION_LAKEFS_SECRET_ACCESS_KEY",
            "LAKEFS_SECRET_ACCESS_KEY",
            "LAKEFS_PASSWORD",
        ),
    )

    def lakefs_secret(self) -> str:
        return self.lakefs_secret_access_key.get_secret_value()


@lru_cache
def get_settings() -> Settings:
    return Settings()


# Backward-compatible module-level accessor
settings = get_settings()
