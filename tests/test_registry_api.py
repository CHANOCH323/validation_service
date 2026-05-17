from __future__ import annotations

from fastapi.testclient import TestClient

from validation_service.main import app
from validation_service.models import ProjectProfile


def test_register_and_list_profile(tmp_path, monkeypatch):
    monkeypatch.setenv("VALIDATION_REGISTRY_PATH", str(tmp_path))
    from validation_service.config import get_settings
    from validation_service.dependencies import get_pipeline, get_registry

    get_settings.cache_clear()
    get_registry.cache_clear()
    get_pipeline.cache_clear()

    client = TestClient(app)
    profile = ProjectProfile(
        profile_id="api_test",
        steps=[{"type": "file_structure", "params": {"required_files": ["a.parquet"]}}],
    )
    response = client.post("/registry/profiles", json=profile.model_dump())
    assert response.status_code == 201

    listed = client.get("/registry/profiles")
    assert "api_test" in listed.json()["profiles"]
