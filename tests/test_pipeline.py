from __future__ import annotations

from unittest.mock import MagicMock

from validation_service.models import LakeFSWebhookPayload, ObjectRef
from validation_service.pipeline import ValidationPipeline
from validation_service.registry_loader import ProfileRegistry


def test_pipeline_extracts_profile_and_passes(tmp_path):
    registry_dir = tmp_path / "registry"
    registry_dir.mkdir()
    (registry_dir / "ner_v1.json").write_text(
        '{"profile_id":"ner_v1","validation_policy":"strict","sampling_ratio":0.05,'
        '"steps":[{"type":"file_structure","params":{"required_files":["data.parquet"]}}]}',
        encoding="utf-8",
    )

    lakefs = MagicMock()
    lakefs.list_objects.return_value = [
        ObjectRef(path="data.parquet", presigned_url="https://example/data.parquet")
    ]

    pipeline = ValidationPipeline(registry=ProfileRegistry(registry_dir), lakefs=lakefs)
    payload = LakeFSWebhookPayload(
        event_type="pre-commit",
        repository_id="datasets",
        branch_id="feature",
        source_ref="feature",
        commit_metadata={"profile": "ner_v1"},
    )
    result = pipeline.run(payload)
    assert result.status == "passed"
    assert result.profile_id == "ner_v1"


def test_pipeline_missing_profile_metadata():
    pipeline = ValidationPipeline(registry=ProfileRegistry(), lakefs=MagicMock())
    payload = LakeFSWebhookPayload(
        event_type="pre-commit",
        repository_id="datasets",
        branch_id="feature",
        source_ref="feature",
        commit_metadata={},
    )
    result = pipeline.run(payload)
    assert result.status == "failed"
    assert result.errors
