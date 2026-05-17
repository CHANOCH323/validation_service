from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ValidationPolicy(str, Enum):
    STRICT = "strict"
    WARN = "warn"


class ProfileStep(BaseModel):
    type: str
    params: dict[str, Any] = Field(default_factory=dict)


class ProjectProfile(BaseModel):
    profile_id: str
    validation_policy: ValidationPolicy = ValidationPolicy.STRICT
    sampling_ratio: float = Field(default=0.05, ge=0.0, le=1.0)
    steps: list[ProfileStep]


class LakeFSWebhookPayload(BaseModel):
    event_type: str
    event_time: str | None = None
    action_name: str | None = None
    hook_id: str | None = None
    repository_id: str
    branch_id: str
    source_ref: str
    commit_message: str | None = None
    committer: str | None = None
    commit_metadata: dict[str, Any] | str | None = None
    commit_id: str | None = None


class ObjectRef(BaseModel):
    path: str
    presigned_url: str | None = None
    size_bytes: int | None = None


class ValidationResponse(BaseModel):
    status: str
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    trace_id: str
    profile_id: str | None = None
