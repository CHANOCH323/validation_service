from __future__ import annotations

import pyarrow as pa
import pandera.pandas as pdp
from pandera import Column, DataFrameSchema

from validation_service import sampler
from validation_service.validators.base import BaseValidator, ValidationContext

_TYPE_MAP = {
    "string": pa.string(),
    "str": pa.string(),
    "int": pa.int64(),
    "int64": pa.int64(),
    "float": pa.float64(),
    "double": pa.float64(),
    "bool": pa.bool_(),
    "object": pa.large_string(),
}

_PANDERA_MAP = {
    "string": pdp.String,
    "str": pdp.String,
    "int": pdp.Int,
    "int64": pdp.Int,
    "float": pdp.Float,
    "double": pdp.Float,
    "bool": pdp.Bool,
    "object": pdp.Object,
}


class SchemaValidator(BaseValidator):
    step_type = "schema"

    def validate(self, ctx: ValidationContext, params: dict) -> list[str]:
        errors: list[str] = []
        filename = params.get("file")
        columns: dict[str, str] = params.get("columns", {})
        strict: bool = params.get("strict", True)

        if not columns:
            return ["schema step requires 'columns' in params"]

        targets = [filename] if filename else sorted(ctx.object_paths)
        for name in targets:
            if not name:
                continue
            if not (name.endswith(".parquet") or name.endswith(".csv")):
                if filename:
                    errors.append(f"Schema validation supports only .parquet/.csv, got: {name}")
                continue

            try:
                obj = ctx.require_object(name)
            except LookupError as exc:
                errors.append(str(exc))
                continue

            url = obj.presigned_url
            assert url is not None

            errors.extend(self._validate_schema(name, url, columns))
            if strict and name.endswith((".parquet", ".csv")):
                errors.extend(self._validate_sample(ctx, name, url, columns))

        return errors

    def _validate_schema(self, name: str, url: str, columns: dict[str, str]) -> list[str]:
        errors: list[str] = []
        if name.endswith(".parquet"):
            schema = sampler.read_parquet_schema(url)
            actual = {field.name: field.type for field in schema}
        else:
            header = sampler.read_csv_header(url)
            actual = {col: pa.string() for col in header}

        for col, expected in columns.items():
            if col not in actual:
                errors.append(f"[{name}] Missing column: {col}")
                continue
            if name.endswith(".parquet"):
                expected_type = _TYPE_MAP.get(expected.lower())
                if expected_type and not pa.types.is_compatible(actual[col], expected_type):
                    errors.append(
                        f"[{name}] Column '{col}' has type {actual[col]}, expected {expected}"
                    )
        return errors

    def _validate_sample(
        self, ctx: ValidationContext, name: str, url: str, columns: dict[str, str]
    ) -> list[str]:
        errors: list[str] = []
        try:
            if name.endswith(".parquet"):
                df = sampler.sample_parquet(url, ctx.sampling_ratio, seed=hash(ctx.trace_id) % 2**32)
            else:
                df = sampler.sample_csv(url, ctx.sampling_ratio, seed=hash(ctx.trace_id) % 2**32)
        except Exception as exc:
            return [f"[{name}] Failed to sample data for Pandera validation: {exc}"]

        schema_columns = {}
        for col, dtype in columns.items():
            pandera_type = _PANDERA_MAP.get(dtype.lower(), pdp.String)
            schema_columns[col] = Column(pandera_type, nullable=False)

        schema = DataFrameSchema(schema_columns, strict=True)
        try:
            schema.validate(df, lazy=True)
        except Exception as exc:
            errors.append(f"[{name}] Pandera content validation failed: {exc}")
        return errors
