from __future__ import annotations

import pytest

from validation_service.models import ObjectRef, ProjectProfile, ValidationPolicy
from validation_service.validators.base import ValidationContext
from validation_service.validators.factory import create_validator
from validation_service.validators.file_existence import FileExistenceValidator
from validation_service.validators.ner_format import NERFormatValidator


def _ctx(files: list[str]) -> ValidationContext:
    profile = ProjectProfile(
        profile_id="test",
        validation_policy=ValidationPolicy.STRICT,
        sampling_ratio=0.1,
        steps=[],
    )
    return ValidationContext(
        repository_id="repo",
        branch_id="feature",
        source_ref="feature",
        commit_id="abc",
        objects=[ObjectRef(path=f, presigned_url=f"https://example/{f}") for f in files],
        profile=profile,
        policy=ValidationPolicy.STRICT,
        sampling_ratio=0.1,
        trace_id="trace-1",
    )


def test_file_existence_missing_required():
    validator = FileExistenceValidator()
    errors = validator.validate(
        _ctx(["train.parquet"]),
        {"required_files": ["train.parquet", "test.parquet"]},
    )
    assert any("test.parquet" in err for err in errors)


def test_file_existence_all_present():
    validator = FileExistenceValidator()
    errors = validator.validate(
        _ctx(["train.parquet", "test.parquet"]),
        {"required_files": ["train.parquet", "test.parquet"]},
    )
    assert errors == []


def test_ner_format_valid_and_invalid():
    validator = NERFormatValidator()
    assert validator._validate_span([0, 5, "PER"]) is None
    assert validator._validate_span([5, 0, "PER"]) is not None
    assert validator._parse_spans('[[0, 2, "ORG"]]') == [[0, 2, "ORG"]]
    assert validator._parse_spans("not-json") is None


def test_factory_unknown_type():
    with pytest.raises(ValueError, match="Unknown validator type"):
        create_validator("unknown_type")


def test_factory_aliases():
    assert create_validator("file_structure").step_type == "file_structure"
    assert create_validator("file_existence").step_type == "file_structure"
