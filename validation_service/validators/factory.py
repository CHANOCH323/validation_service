from __future__ import annotations

from validation_service.validators.base import BaseValidator
from validation_service.validators.file_existence import FileExistenceValidator
from validation_service.validators.ner_format import NERFormatValidator
from validation_service.validators.range_validator import RangeValidator
from validation_service.validators.regex_validator import RegexValidator
from validation_service.validators.schema_validator import SchemaValidator

VALIDATOR_REGISTRY: dict[str, type[BaseValidator]] = {
    "file_structure": FileExistenceValidator,
    "file_existence": FileExistenceValidator,
    "schema": SchemaValidator,
    "regex": RegexValidator,
    "range": RangeValidator,
    "ner_format": NERFormatValidator,
}


def create_validator(step_type: str) -> BaseValidator:
    key = step_type.strip().lower()
    try:
        cls = VALIDATOR_REGISTRY[key]
    except KeyError as exc:
        supported = ", ".join(sorted(VALIDATOR_REGISTRY))
        raise ValueError(f"Unknown validator type '{step_type}'. Supported: {supported}") from exc
    return cls()
