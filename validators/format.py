"""
FormatValidator — checks structural correctness: JSON validity, schema, required fields.
"""

import json
import re
from typing import Any


class FormatValidator:
    """Checks structural correctness: JSON validity, schema compliance, field presence."""

    def __init__(self, model, threshold: float = 0.7):
        self.model = model
        self.threshold = threshold

    def validate(self, content: str, context: dict | None = None) -> dict[str, Any]:
        """Validate the format of the content."""
        context = context or {}
        expected_schema = context.get("schema", {})
        required_fields = context.get("required_fields", [])

        failures = []

        # Check 1: Is it valid JSON?
        is_json, json_error = self._check_json(content)
        if not is_json:
            failures.append({
                "check": "json_validity",
                "reason": f"Invalid JSON: {json_error}",
            })

        # Check 2: Required fields present (if JSON)
        if is_json:
            try:
                data = json.loads(content) if isinstance(content, str) else content
                for field in required_fields:
                    if field not in data:
                        failures.append({
                            "check": "required_field",
                            "reason": f"Required field '{field}' is missing.",
                        })
            except Exception:
                pass

        # Check 3: Schema compliance (if provided and valid JSON)
        if is_json and expected_schema:
            try:
                data = json.loads(content) if isinstance(content, str) else content
                schema_failures = self._check_schema(data, expected_schema)
                failures.extend(schema_failures)
            except Exception:
                pass

        # Check 4: General structure (if not JSON)
        if not is_json:
            struct_result = self._check_general_structure(content)
            failures.extend(struct_result)

        total_checks = max(1, 4 if not is_json else 2 + len(required_fields))
        score = max(0, 100 - (len(failures) * (100 / total_checks)))
        status = "PASS" if score >= self.threshold * 100 else "FAIL"

        return {
            "dimension": "format",
            "score": int(score),
            "status": status,
            "is_json": is_json,
            "failures": failures,
            "details": f"{len(failures)} format issue(s) found.",
        }

    def _check_json(self, content: str) -> tuple[bool, str | None]:
        """Check if content is valid JSON."""
        if not content or not content.strip():
            return False, "Empty content"
        try:
            json.loads(content)
            return True, None
        except json.JSONDecodeError as e:
            return False, str(e)

    def _check_schema(self, data: dict, schema: dict) -> list[dict]:
        """Check data against a JSON schema (simple validation)."""
        failures = []
        required = schema.get("required", [])
        properties = schema.get("properties", {})

        for field in required:
            if field not in data:
                failures.append({"check": "schema_required", "reason": f"Required field '{field}' missing."})

        for field, expected_type in properties.items():
            if field in data:
                actual = type(data[field]).__name__
                if isinstance(expected_type, str) and actual != expected_type:
                    failures.append({
                        "check": "schema_type",
                        "reason": f"Field '{field}' should be {expected_type}, got {actual}.",
                    })
        return failures

    def _check_general_structure(self, content: str) -> list[dict]:
        """Check structural elements for non-JSON content."""
        failures = []
        if len(content.strip()) < 20:
            failures.append({"check": "min_length", "reason": "Content is too short to be meaningful."})
        for open_b, close_b in [("(", ")"), ("[", "]"), ("{", "}")]:
            if content.count(open_b) != content.count(close_b):
                failures.append({
                    "check": "balanced_brackets",
                    "reason": f"Unbalanced {open_b}/{close_b} brackets.",
                })
        return failures
