from __future__ import annotations

from functools import lru_cache

from fastapi import Header, HTTPException

from validation_service.config import Settings, get_settings
from validation_service.lakefs_client import LakeFSClient
from validation_service.pipeline import ValidationPipeline
from validation_service.registry_loader import ProfileRegistry


@lru_cache
def get_registry() -> ProfileRegistry:
    return ProfileRegistry(get_settings().registry_path)


@lru_cache
def get_pipeline() -> ValidationPipeline:
    return ValidationPipeline(registry=get_registry(), lakefs=LakeFSClient(app_settings=get_settings()))


def verify_registry_api_key(
    settings: Settings,
    x_registry_api_key: str | None = Header(default=None, alias="X-Registry-Api-Key"),
) -> None:
    expected = settings.registry_api_key
    if expected is None:
        return
    if x_registry_api_key != expected.get_secret_value():
        raise HTTPException(status_code=401, detail="Invalid or missing registry API key")
