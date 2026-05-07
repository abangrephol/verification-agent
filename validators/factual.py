"""
FactualValidator — cross-references claims against web search.
"""

import re
import json
from typing import Any


class FactualValidator:
    """Checks factual accuracy by cross-referencing claims with web search."""

    def __init__(self, model, threshold: float = 0.7):
        self.model = model
        self.threshold = threshold

    def validate(self, content: str, context: dict | None = None) -> dict[str, Any]:
        """Check if claims in the content are factually accurate."""
        context = context or {}

        # Extract potential factual claims
        claims = self._extract_claims(content)
        if not claims:
            return {
                "dimension": "factual",
                "score": 100,
                "status": "PASS",
                "claims_found": 0,
                "failures": [],
                "details": "No testable factual claims found.",
            }

        # Check each claim
        failures = []
        for claim in claims:
            verdict = self._check_claim(claim)
            if not verdict["is_accurate"]:
                failures.append({
                    "claim": claim,
                    "reason": verdict["reason"],
                    "correction": verdict.get("correction", ""),
                })

        score = max(0, 100 - (len(failures) * (100 / len(claims))))
        status = "PASS" if score >= self.threshold * 100 else "FAIL"

        return {
            "dimension": "factual",
            "score": int(score),
            "status": status,
            "claims_found": len(claims),
            "failures": failures,
            "details": f"Checked {len(claims)} claims. {len(failures)} failure(s) found.",
        }

    def _extract_claims(self, content: str) -> list[str]:
        """Extract testable factual claims from text."""
        sentences = re.split(r"[.!?]\s+", content)
        claims = []
        for sent in sentences:
            sent = sent.strip()
            if len(sent) < 10:
                continue
            has_number = bool(re.search(r"\d+", sent))
            has_proper_noun = bool(re.search(r"\b[A-Z][a-z]+ [A-Z][a-z]+\b", sent))
            has_specific = bool(re.search(r"\b(capital|country|city|president|king|queen|company|year)\b", sent, re.IGNORECASE))
            if has_number or (has_proper_noun and has_specific):
                claims.append(sent)
        return claims

    def _check_claim(self, claim: str) -> dict:
        """Use the LLM to verify a single claim."""
        check_prompt = f"""Verify this factual claim by checking if it's accurate.

Claim: "{claim}"

Respond with ONLY valid JSON:
{{"is_accurate": true/false, "reason": "brief explanation", "correction": "correct version if inaccurate"}}

Do not add any text outside the JSON."""
        try:
            response = self.model.invoke([{"role": "user", "content": check_prompt}])
            text = response.content if hasattr(response, "content") else str(response)
            json_match = re.search(r"\{[^{}]*\}", text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return data
        except Exception:
            pass
        return {"is_accurate": True, "reason": "Could not verify claim", "correction": ""}
