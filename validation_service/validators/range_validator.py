from __future__ import annotations

from validation_service import sampler
from validation_service.validators.base import BaseValidator, ValidationContext


class RangeValidator(BaseValidator):
    step_type = "range"

    def validate(self, ctx: ValidationContext, params: dict) -> list[str]:
        filename: str = params["file"]
        column: str = params["column"]
        minimum = params.get("min")
        maximum = params.get("max")

        try:
            obj = ctx.require_object(filename)
        except LookupError as exc:
            return [str(exc)]

        url = obj.presigned_url
        assert url is not None

        df = self._load_sample(ctx, filename, url)
        if column not in df.columns:
            return [f"[{filename}] Column '{column}' not found"]

        series = df[column]
        errors: list[str] = []
        if minimum is not None:
            below = series < minimum
            if below.any():
                errors.append(
                    f"[{filename}] {int(below.sum())} value(s) in '{column}' are below {minimum}"
                )
        if maximum is not None:
            above = series > maximum
            if above.any():
                errors.append(
                    f"[{filename}] {int(above.sum())} value(s) in '{column}' are above {maximum}"
                )
        return errors

    def _load_sample(self, ctx: ValidationContext, name: str, url: str):
        seed = hash(ctx.trace_id) % 2**32
        if name.endswith(".parquet"):
            return sampler.sample_parquet(url, ctx.sampling_ratio, seed=seed)
        if name.endswith(".csv"):
            return sampler.sample_csv(url, ctx.sampling_ratio, seed=seed)
        raise ValueError(f"Unsupported file type for range validation: {name}")
