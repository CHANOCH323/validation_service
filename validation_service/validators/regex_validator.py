from __future__ import annotations

import re

from validation_service import sampler
from validation_service.validators.base import BaseValidator, ValidationContext


class RegexValidator(BaseValidator):
    step_type = "regex"

    def validate(self, ctx: ValidationContext, params: dict) -> list[str]:
        errors: list[str] = []
        filename: str = params["file"]
        pattern: str = params["pattern"]
        column: str | None = params.get("column")
        field: str | None = params.get("field")
        regex = re.compile(pattern)

        try:
            obj = ctx.require_object(filename)
        except LookupError as exc:
            return [str(exc)]

        url = obj.presigned_url
        assert url is not None

        if filename.endswith(".json"):
            payload = sampler.read_json(url)
            value = payload
            if field:
                if field not in payload:
                    return [f"[{filename}] JSON field '{field}' not found"]
                value = payload[field]
            if not isinstance(value, str) or not regex.fullmatch(value):
                errors.append(f"[{filename}] Value does not match pattern '{pattern}'")
            return errors

        if not column:
            return ["regex step on tabular files requires 'column' in params"]

        df = self._load_sample(ctx, filename, url)
        if column not in df.columns:
            return [f"[{filename}] Column '{column}' not found"]

        invalid = df[~df[column].astype(str).str.fullmatch(pattern, na=False)]
        if not invalid.empty:
            errors.append(
                f"[{filename}] {len(invalid)} row(s) in '{column}' failed regex '{pattern}'"
            )
        return errors

    def _load_sample(self, ctx: ValidationContext, name: str, url: str):
        seed = hash(ctx.trace_id) % 2**32
        if name.endswith(".parquet"):
            return sampler.sample_parquet(url, ctx.sampling_ratio, seed=seed)
        if name.endswith(".csv"):
            return sampler.sample_csv(url, ctx.sampling_ratio, seed=seed)
        raise ValueError(f"Unsupported file type for regex validation: {name}")
