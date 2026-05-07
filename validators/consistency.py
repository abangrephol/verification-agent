"""
ConsistencyValidator — checks for internal contradictions in output.
"""

import re
import json
from typing import Any


class ConsistencyValidator:
    """Checks for internal contradictions within the content."""

    def __init__(self, model, threshold: float = 0.7):
        self.model = model
        self.threshold = threshold

    def validate(self, content: str, context: dict | None = None) -> dict[str, Any]:
        """Detect internal contradictions in the content."""
        context = context or {}
        contradictions = []

        # Check 1: Count mismatches (e.g., "5 steps" but lists 6)
        step_matches = re.findall(r"(\d+)\s+(step|item|point|task)", content, re.IGNORECASE)
        listed_items = len(re.findall(r"^\s*[-*•]\s+", content, re.MULTILINE))
        for count_str, _ in step_matches:
            count = int(count_str)
            if listed_items > 0 and abs(count - listed_items) >= 1:
                contradictions.append({
                    "type": "count_mismatch",
                    "claim": f"States {count} items but lists {listed_items}.",
                })

        # Check 2: Use LLM to find logical contradictions
        llm_contradictions = self._find_llm_contradictions(content)
        contradictions.extend(llm_contradictions)

        score = max(0, 100 - (len(contradictions) * 25))
        status = "PASS" if score >= self.threshold * 100 else "FAIL"

        return {
            "dimension": "consistency",
            "score": int(score),
            "status": status,
            "contradictions_found": len(contradictions),
            "failures": contradictions,
            "details": f"{len(contradictions)} contradiction(s) found.",
        }

    def _find_llm_contradictions(self, content: str) -> list[dict]:
        """Use LLM to detect subtle logical contradictions."""
        prompt = f"""Find any internal contradictions in this content. A contradiction is when two statements cannot both be true.

Content:
{content[:2000]}

Respond with ONLY valid JSON:
{{"contradictions": [
  {{"type": "logical", "statement_a": "...", "statement_b": "...", "explanation": "why they contradict"}}
]}}

If no contradictions found, return: {{"contradictions": []}}"""
        try:
            response = self.model.invoke([{"role": "user", "content": prompt}])
            text = response.content if hasattr(response, "content") else str(response)
            json_match = re.search(r"\{[^{}]*\}", text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return data.get("contradictions", [])
        except Exception:
            pass
        return []
