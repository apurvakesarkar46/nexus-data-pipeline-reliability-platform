"""Configurable AI service wrapper with timeout handling, structured JSON validation, and deterministic fallback."""
from __future__ import annotations

from typing import Any, Dict

import httpx

from app.config import settings
from app.modules.zaid_ai_recovery.fallback_engine import generate_fallback_diagnosis
from app.modules.zaid_ai_recovery.prompt_templates import SYSTEM_PROMPT, build_diagnosis_user_prompt
from app.modules.zaid_ai_recovery.response_validator import validate_ai_response


def get_ai_status() -> Dict[str, Any]:
    live_ready = bool(settings.AI_ENABLED and settings.AI_API_KEY)
    return {
        "ai_enabled": settings.AI_ENABLED,
        "provider": settings.AI_PROVIDER,
        "model": settings.AI_MODEL,
        "api_key_configured": bool(settings.AI_API_KEY),
        "live_mode_available": live_ready,
        "active_mode": "live_llm" if live_ready else "deterministic_fallback",
        "mode_label": (
            f"Live AI ({settings.AI_MODEL})"
            if live_ready
            else "Deterministic Fallback Mode (AI credentials not configured or disabled)"
        ),
        "safety_guarantee": "AI cannot execute SQL, shell commands, or recovery actions. Numeric impact is always Python/SQL computed.",
    }


def run_ai_diagnosis(context: Dict[str, Any], force_fallback: bool = False) -> Dict[str, Any]:
    """Call configured LLM provider if available; otherwise cleanly fall back to deterministic engine."""
    inc_id = context["incident_id"]
    use_live = bool(settings.AI_ENABLED and settings.AI_API_KEY and not force_fallback)

    if not use_live:
        fb = generate_fallback_diagnosis(context)
        return {
            "mode": "deterministic_fallback",
            "provider": "nexus_deterministic_fallback",
            "model_name": "evidence-rules-v1",
            "raw_validated": True,
            "fallback_reason": (
                "AI service explicitly disabled or forced fallback."
                if (not settings.AI_ENABLED or force_fallback)
                else "AI_API_KEY not configured in environment."
            ),
            "diagnosis": fb,
        }

    # Live OpenAI-compatible HTTP call with strict timeout and response validation
    url = f"{settings.AI_API_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.AI_API_KEY}",
        "Content-Type": "application/json",
    }
    body = {
        "model": settings.AI_MODEL,
        "temperature": 0.1,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_diagnosis_user_prompt(context)},
        ],
    }

    try:
        with httpx.Client(timeout=settings.AI_TIMEOUT_SECONDS) as client:
            resp = client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
            raw_content = data["choices"][0]["message"]["content"]
    except Exception as exc:
        fb = generate_fallback_diagnosis(context)
        return {
            "mode": "deterministic_fallback",
            "provider": "nexus_deterministic_fallback",
            "model_name": "evidence-rules-v1",
            "raw_validated": False,
            "fallback_reason": f"Live AI provider unavailable or timed out: {exc}",
            "diagnosis": fb,
        }

    ok, parsed, err = validate_ai_response(raw_content, inc_id)
    if not ok or parsed is None:
        fb = generate_fallback_diagnosis(context)
        return {
            "mode": "deterministic_fallback",
            "provider": "nexus_deterministic_fallback",
            "model_name": "evidence-rules-v1",
            "raw_validated": False,
            "fallback_reason": f"Live AI output rejected by contract validator: {err}",
            "diagnosis": fb,
        }

    parsed.setdefault("diagnostic_checks", ["Cross-verify cited evidence_refs before approving recovery."])
    parsed.setdefault("expected_outcomes", ["Deterministic post-recovery verification passes."])
    parsed.setdefault("approval_requirements", ["Explicit human approval required before any recovery action."])
    return {
        "mode": "live_llm",
        "provider": settings.AI_PROVIDER,
        "model_name": settings.AI_MODEL,
        "raw_validated": True,
        "fallback_reason": None,
        "diagnosis": parsed,
    }
