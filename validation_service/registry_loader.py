from __future__ import annotations

import json
from pathlib import Path

from validation_service.config import get_settings
from validation_service.models import ProjectProfile


class ProfileNotFoundError(KeyError):
    pass


class ProfileRegistry:
    """Loads project profiles from a local directory or S3 prefix."""

    def __init__(self, registry_path: Path | str | None = None) -> None:
        self._path = Path(registry_path) if registry_path else get_settings().registry_path
        self._cache: dict[str, ProjectProfile] = {}

    def save(self, profile: ProjectProfile) -> Path:
        """Persist a profile to the local filesystem registry."""
        path_str = str(self._path)
        if path_str.startswith("s3://"):
            raise NotImplementedError("Profile registration to S3 registry is not supported via API")
        base = Path(self._path)
        base.mkdir(parents=True, exist_ok=True)
        target = base / f"{profile.profile_id}.json"
        target.write_text(
            profile.model_dump_json(indent=2),
            encoding="utf-8",
        )
        self._cache[profile.profile_id] = profile
        return target

    def list_profile_ids(self) -> list[str]:
        path_str = str(self._path)
        if path_str.startswith("s3://"):
            raise NotImplementedError("Listing S3 registry profiles is not implemented")
        base = Path(self._path)
        if not base.is_dir():
            return []
        return sorted(p.stem for p in base.glob("*.json"))

    def load(self, profile_id: str) -> ProjectProfile:
        if profile_id in self._cache:
            return self._cache[profile_id]

        profile = self._load_from_storage(profile_id)
        self._cache[profile_id] = profile
        return profile

    def _load_from_storage(self, profile_id: str) -> ProjectProfile:
        path_str = str(self._path)
        if path_str.startswith("s3://"):
            return self._load_from_s3(path_str, profile_id)
        return self._load_from_filesystem(self._path, profile_id)

    def _load_from_filesystem(self, base: Path, profile_id: str) -> ProjectProfile:
        candidates = [
            base / f"{profile_id}.json",
            base / profile_id / "profile.json",
        ]
        for candidate in candidates:
            if candidate.is_file():
                data = json.loads(candidate.read_text(encoding="utf-8"))
                return ProjectProfile.model_validate(data)
        raise ProfileNotFoundError(f"No profile config found for '{profile_id}' in {base}")

    def _load_from_s3(self, s3_uri: str, profile_id: str) -> ProjectProfile:
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError("boto3 is required for S3 registry paths") from exc

        _, _, bucket_key = s3_uri.partition("s3://")
        bucket, _, prefix = bucket_key.partition("/")
        prefix = prefix.rstrip("/")
        key = f"{prefix}/{profile_id}.json" if prefix else f"{profile_id}.json"

        client = boto3.client("s3")
        obj = client.get_object(Bucket=bucket, Key=key)
        data = json.loads(obj["Body"].read().decode("utf-8"))
        return ProjectProfile.model_validate(data)
