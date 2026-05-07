"""
Core verification engine — routes content to appropriate validators and computes scores.
"""

from typing import Any
from validators import (
    FormatValidator,
    FactualValidator,
    ConsistencyValidator,
    CompletenessValidator,
)

DEFAULT_WEIGHTS = {
    "format": 0.10,
    "factual": 0.40,
    "consistency": 0.25,
    "completeness": 0.25,
}


class VerificationEngine:
    """Routes content to validators and computes weighted scores."""

    def __init__(self, model, weights: dict[str, float] | None = None):
        self.model = model
        self.weights = weights or DEFAULT_WEIGHTS

        self._format = FormatValidator(model)
        self._factual = FactualValidator(model)
        self._consistency = ConsistencyValidator(model)
        self._completeness = CompletenessValidator(model)

    def verify(
        self,
        content: str,
        dimensions: list[str] | None = None,
        context: dict | None = None,
    ) -> dict[str, Any]:
        """Run verification across specified dimensions (or all if None)."""
        dimensions = dimensions or ["format", "factual", "consistency", "completeness"]
        context = context or {}

        results = {}
        for dim in dimensions:
            if dim == "format":
                results["format"] = self._format.validate(content, context)
            elif dim == "factual":
                results["factual"] = self._factual.validate(content, context)
            elif dim == "consistency":
                results["consistency"] = self._consistency.validate(content, context)
            elif dim == "completeness":
                results["completeness"] = self._completeness.validate(content, context)

        # Compute weighted overall score
        overall = sum(
            results[dim]["score"] * self.weights.get(dim, 0.25)
            for dim in results
        )

        return {
            "content": content[:500] + ("..." if len(content) > 500 else ""),
            "overall_score": int(overall),
            "dimensions": results,
            "weights": self.weights,
        }

    def verify_batch(
        self,
        items: list[dict],
        dimensions: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Verify multiple items sequentially."""
        return [
            self.verify(item.get("content", ""), dimensions, item.get("context"))
            for item in items
        ]
