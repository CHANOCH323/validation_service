from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, Request, Response
from fastapi.responses import JSONResponse

from validation_service.config import Settings, get_settings
from validation_service.dependencies import get_pipeline, get_registry, verify_registry_api_key
from validation_service.logging_config import configure_logging
from validation_service.models import LakeFSWebhookPayload, ProjectProfile, ValidationResponse
from validation_service.pipeline import ValidationPipeline
from validation_service.registry_loader import ProfileRegistry

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings)
    logger.info(
        "Validation service started",
        extra={
            "registry_path": str(settings.registry_path),
            "lakefs_host": settings.lakefs_host,
        },
    )
    yield


app = FastAPI(
    title="lakeFS Data Validation Service",
    description="Config-driven validation layer for lakeFS pre-commit hooks",
    version="0.2.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def request_logging(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    logger.info(
        "%s %s -> %s (%.1fms)",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    return response


@app.get("/health")
def health(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    return {"status": "ok", "registry_path": str(settings.registry_path)}


@app.get("/registry/profiles")
def list_profiles(registry: ProfileRegistry = Depends(get_registry)) -> dict[str, list[str]]:
    return {"profiles": registry.list_profile_ids()}


@app.post("/registry/profiles", status_code=201)
def register_profile(
    profile: ProjectProfile,
    registry: ProfileRegistry = Depends(get_registry),
    settings: Settings = Depends(get_settings),
    x_registry_api_key: str | None = Header(default=None, alias="X-Registry-Api-Key"),
) -> dict[str, str]:
    verify_registry_api_key(settings, x_registry_api_key)
    path = registry.save(profile)
    logger.info("Registered profile %s at %s", profile.profile_id, path)
    return {"profile_id": profile.profile_id, "path": str(path)}


@app.post("/webhook/validate")
async def validate_commit(
    request: Request,
    pipeline: ValidationPipeline = Depends(get_pipeline),
) -> Response:
    """lakeFS pre-commit webhook: 200 allows commit, 4xx blocks with error body."""
    body = await request.json()
    payload = LakeFSWebhookPayload.model_validate(body)
    logger.info(
        "Webhook event",
        extra={
            "event_type": payload.event_type,
            "repository": payload.repository_id,
            "branch": payload.branch_id,
        },
    )
    result = pipeline.run(payload)
    return _to_hook_response(result)


@app.post("/validate")
async def validate_manual(
    payload: LakeFSWebhookPayload,
    pipeline: ValidationPipeline = Depends(get_pipeline),
) -> Response:
    result = pipeline.run(payload)
    return _to_hook_response(result)


def _to_hook_response(result: ValidationResponse) -> Response:
    body = result.model_dump()
    if result.status == "passed":
        return JSONResponse(status_code=200, content=body)

    message = {
        "message": "Validation failed",
        "errors": result.errors,
        "warnings": result.warnings,
        "trace_id": result.trace_id,
        "profile_id": result.profile_id,
    }
    return JSONResponse(status_code=400, content=message)


def run() -> None:
    import uvicorn

    settings = get_settings()
    configure_logging(settings)
    uvicorn.run(
        "validation_service.main:app",
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
        reload=False,
    )


if __name__ == "__main__":
    run()
