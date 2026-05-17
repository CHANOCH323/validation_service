from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from validation_service.models import ObjectRef, ProjectProfile, ValidationPolicy


@dataclass
class ValidationContext:
    repository_id: str
    branch_id: str
    source_ref: str
    commit_id: str | None
    objects: list[ObjectRef]
    profile: ProjectProfile
    policy: ValidationPolicy
    sampling_ratio: float
    trace_id: str
    object_paths: set[str] = field(init=False)

    def __post_init__(self) -> None:
        self.object_paths = {self._basename(obj.path) for obj in self.objects}

    @staticmethod
    def _basename(path: str) -> str:
        return path.rsplit("/", 1)[-1]

    def find_object(self, filename: str) -> ObjectRef | None:
        for obj in self.objects:
            if self._basename(obj.path) == filename or obj.path == filename:
                return obj
        return None

    def require_object(self, filename: str) -> ObjectRef:
        obj = self.find_object(filename)
        if obj is None:
            raise LookupError(f"Object '{filename}' not found in commit")
        if not obj.presigned_url:
            raise LookupError(f"No presigned URL available for '{filename}'")
        return obj


class BaseValidator(ABC):
    """Base class for all config-driven validation steps."""

    step_type: str

    @abstractmethod
    def validate(self, ctx: ValidationContext, params: dict) -> list[str]:
        """Return a list of human-readable error messages (empty if valid)."""
