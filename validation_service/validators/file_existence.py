from __future__ import annotations

import re

from validation_service.validators.base import BaseValidator, ValidationContext


class FileExistenceValidator(BaseValidator):
    step_type = "file_structure"

    def validate(self, ctx: ValidationContext, params: dict) -> list[str]:
        errors: list[str] = []
        required_files: list[str] = params.get("required_files", [])
        patterns: list[str] = params.get("required_patterns", [])

        for filename in required_files:
            if filename not in ctx.object_paths and not ctx.find_object(filename):
                errors.append(f"Missing required file: {filename}")

        for pattern in patterns:
            regex = re.compile(pattern)
            if not any(regex.search(path) for path in ctx.object_paths):
                errors.append(f"No file matches required pattern: {pattern}")

        naming_rules: dict[str, str] = params.get("naming_rules", {})
        for path in ctx.object_paths:
            for field, rule in naming_rules.items():
                if field == "regex" and not re.match(rule, path):
                    errors.append(f"File '{path}' does not match naming rule: {rule}")

        return errors
