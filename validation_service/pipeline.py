from __future__ import annotations

import json
import uuid

from validation_service.lakefs_client import LakeFSClient
from validation_service.models import (
    LakeFSWebhookPayload,
    ProjectProfile,
    ValidationPolicy,
    ValidationResponse,
)
from validation_service.registry_loader import ProfileNotFoundError, ProfileRegistry
from validation_service.validators.base import ValidationContext
from validation_service.validators.factory import create_validator
from validation_service.config import get_settings


class ValidationPipeline:
    def __init__(
        self,
        registry: ProfileRegistry | None = None,
        lakefs: LakeFSClient | None = None,
    ) -> None:
        self._registry = registry or ProfileRegistry()
        self._lakefs = lakefs or LakeFSClient()

    def run(self, payload: LakeFSWebhookPayload) -> ValidationResponse:
        trace_id = str(uuid.uuid4())
        profile_id = self._extract_profile_id(payload)
        if not profile_id:
            return ValidationResponse(
                status="failed",
                errors=[
                    f"Commit metadata must include "
                    f"'{get_settings().profile_metadata_key}=<profile_id>'"
                ],
                trace_id=trace_id,
            )

        try:
            profile = self._registry.load(profile_id)
        except ProfileNotFoundError:
            return ValidationResponse(
                status="failed",
                errors=[f"Unknown validation profile: {profile_id}"],
                trace_id=trace_id,
                profile_id=profile_id,
            )

        objects = self._lakefs.list_objects(
            repository=payload.repository_id,
            ref=payload.source_ref,
        )

        ctx = ValidationContext(
            repository_id=payload.repository_id,
            branch_id=payload.branch_id,
            source_ref=payload.source_ref,
            commit_id=payload.commit_id,
            objects=objects,
            profile=profile,
            policy=profile.validation_policy,
            sampling_ratio=profile.sampling_ratio,
            trace_id=trace_id,
        )

        errors: list[str] = []
        warnings: list[str] = []

        for step in profile.steps:
            validator = create_validator(step.type)
            step_errors = validator.validate(ctx, step.params)
            if profile.validation_policy == ValidationPolicy.WARN:
                warnings.extend(step_errors)
            else:
                errors.extend(step_errors)

        status = "passed" if not errors else "failed"
        return ValidationResponse(
            status=status,
            errors=errors,
            warnings=warnings,
            trace_id=trace_id,
            profile_id=profile_id,
        )

    def _extract_profile_id(self, payload: LakeFSWebhookPayload) -> str | None:
        metadata = payload.commit_metadata
        if metadata is None:
            return None
        if isinstance(metadata, str):
            try:
                metadata = json.loads(metadata)
            except json.JSONDecodeError:
                for part in metadata.split(","):
                    if "=" in part:
                        key, value = part.split("=", 1)
                        if key.strip() == get_settings().profile_metadata_key:
                            return value.strip()
                return None
        if isinstance(metadata, dict):
            value = metadata.get(get_settings().profile_metadata_key)
            return str(value) if value is not None else None
        return None
