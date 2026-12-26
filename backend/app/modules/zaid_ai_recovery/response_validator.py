"""Strict validator for AI structured JSON output contract (Advanced Requirement A4)."""
from __future__ import annotations

import json
import re
from typing import Any, Dict, Tuple

from app.schemas import AIDiagnosisContract

DANGEROUS_PATTERNS = [
    r"\bDROP\s+TABLE\b",
    r"\bDELETE\s+FROM\b",
    r"\bTRUNCATE\s+TABLE\b",
    r"\brm\s+-rf\b",
    r"\bexec\s*\(",
]


def _extract_json_block(raw_text: str) -> str:
    cleaned = raw_text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL)
    if fence:
        return fence.group(1)
    first = cleaned.find("{")
    last = cleaned.rfind("}")
    if first != -1 and last != -1 and last > first:
        return cleaned[first : last + 1]
    return cleaned


def validate_ai_response(raw_text: str, expected_incident_id: str) -> Tuple[bool, Dict[str, Any] | None, str | None]:
    """Validate LLM output against AIDiagnosisContract and safety filters."""
    if not raw_text or not isinstance(raw_text, str):
        return False, None, "Empty or non-string AI response."

    json_str = _extract_json_block(raw_text)
    try:
        parsed = json.loads(json_str)
    except json.JSONDecodeError as exc:
        return False, None, f"Malformed JSON from AI provider: {exc}"

    if not isinstance(parsed, dict):
        return False, None, "AI response JSON root must be an object."

    # Normalize incident_id if missing
    if not parsed.get("incident_id"):
        return False, None, "Missing required field 'incident_id'."
    if parsed["incident_id"] != expected_incident_id:
        parsed["incident_id"] = expected_incident_id

    # Normalize confidence casing
    conf = str(parsed.get("confidence", "")).strip()
    conf_map = {
        "high": "High",
        "medium": "Medium",
        "low": "Low",
        "needs investigation": "Needs Investigation",
    }
    if conf.lower() in conf_map:
        parsed["confidence"] = conf_map[conf.lower()]

    # Reject dangerous executable suggestions
    serialized = json.dumps(parsed)
    for pat in DANGEROUS_PATTERNS:
        if re.search(pat, serialized, flags=re.IGNORECASE):
            return False, None, f"Safety filter blocked unsafe command pattern matching '{pat}'."

    try:
        validated = AIDiagnosisContract.model_validate(parsed)
        return True, validated.model_dump(), None
    except Exception as exc:
        return False, None, f"Schema validation failed: {exc}"
