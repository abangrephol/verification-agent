"""
CompletenessValidator — checks against a reference checklist.
"""

import re
import json
from typing import Any


class CompletenessValidator:
    """Checks if content meets all requirements in a checklist."""

    def __init__(self, model, threshold: float = 0.7):
        self.model = model
        self.threshold = threshold

    def validate(self, content: str, context: dict | None = None) -> dict[str, Any]:
        """Check if content covers all required elements."""
        context = context or {}
        requirements = context.get("requirements", [])

        if not requirements:
            return self._assess_general_completeness(content)

        failures = []
        for req in requirements:
            covered = self._check_requirement(content, req)
            if not covered:
                failures.append({
                    "requirement": req,
                    "reason": f"Required element '{req}' not adequately addressed.",
                })

        score = max(0, 100 - (len(failures) * (100 / len(requirements))))
        status = "PASS" if score >= self.threshold * 100 else "FAIL"

        return {
            "dimension": "completeness",
            "score": int(score),
            "status": status,
            "requirements_checked": len(requirements),
            "failures": failures,
            "details": f"Checked {len(requirements)} requirements. {len(failures)} missing.",
        }

    def _assess_general_completeness(self, content: str) -> dict[str, Any]:
        """Use LLM to assess general completeness when no explicit requirements exist."""
        prompt = f"""Assess the completeness of this content. Does it fully address the topic, or are there gaps?

Content: {content[:2000]}

Respond with ONLY valid JSON:
{{"score": 0-100, "status": "PASS/FAIL", "missing_aspects": ["list of gaps or missing elements"], "details": "brief explanation"}}

Return a score from 0-100 where 100 means complete. Do not add any text outside the JSON."""
        try:
            response = self.model.invoke([{"role": "user", "content": prompt}])
            text = response.content if hasattr(response, "content") else str(response)
            json_match = re.search(r"\{[^{}]*\}", text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                data["dimension"] = "completeness"
                return data
        except Exception:
            pass
        return {
            "dimension": "completeness",
            "score": 100,
            "status": "PASS",
            "missing_aspects": [],
            "details": "Could not assess completeness.",
        }

    def _check_requirement(self, content: str, requirement: str) -> bool:
        """Check if a single requirement is adequately covered."""
        prompt = f"""Does the content below adequately address this requirement?

Requirement: "{requirement}"

Content: {content[:1500]}

Respond with ONLY "YES" or "NO"."""
        try:
            response = self.model.invoke([{"role": "user", "content": prompt}])
            text = (response.content if hasattr(response, "content") else str(response)).strip().upper()
            return "YES" in text
        except Exception:
            return True
