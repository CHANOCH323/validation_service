from __future__ import annotations

import json

from validation_service import sampler
from validation_service.validators.base import BaseValidator, ValidationContext


class NERFormatValidator(BaseValidator):
    """
    Validates NER spans encoded as list[list[int, int, str]] per row.
    Each span: [start, end, label] with 0 <= start < end and non-empty label.
    """

    step_type = "ner_format"

    def validate(self, ctx: ValidationContext, params: dict) -> list[str]:
        filename: str = params["file"]
        column: str = params.get("column", "entities")

        try:
            obj = ctx.require_object(filename)
        except LookupError as exc:
            return [str(exc)]

        url = obj.presigned_url
        assert url is not None

        df = self._load_sample(ctx, filename, url)
        if column not in df.columns:
            return [f"[{filename}] Column '{column}' not found"]

        errors: list[str] = []
        for idx, raw in df[column].items():
            spans = self._parse_spans(raw)
            if spans is None:
                errors.append(f"[{filename}] row {idx}: invalid entities payload")
                continue
            for span_idx, span in enumerate(spans):
                span_error = self._validate_span(span)
                if span_error:
                    errors.append(f"[{filename}] row {idx} span {span_idx}: {span_error}")
        return errors

    def _parse_spans(self, raw) -> list | None:
        if raw is None:
            return []
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except json.JSONDecodeError:
                return None
        if not isinstance(raw, list):
            return None
        return raw

    def _validate_span(self, span) -> str | None:
        if not isinstance(span, list) or len(span) != 3:
            return "expected [start, end, label]"
        start, end, label = span
        if not isinstance(start, int) or not isinstance(end, int):
            return "start and end must be integers"
        if not isinstance(label, str) or not label.strip():
            return "label must be a non-empty string"
        if start < 0 or end <= start:
            return "requires 0 <= start < end"
        return None

    def _load_sample(self, ctx: ValidationContext, name: str, url: str):
        seed = hash(ctx.trace_id) % 2**32
        if name.endswith(".parquet"):
            return sampler.sample_parquet(url, ctx.sampling_ratio, seed=seed)
        if name.endswith(".csv"):
            return sampler.sample_csv(url, ctx.sampling_ratio, seed=seed)
        raise ValueError(f"Unsupported file type for NER validation: {name}")
