"""Tests for Member 3 (Zaid) - AI structured output validation and deterministic fallback mode."""
from __future__ import annotations

from app.modules.zaid_ai_recovery.response_validator import validate_ai_response
from app.modules.zaid_ai_recovery.fallback_engine import generate_fallback_diagnosis


def test_response_validator_accepts_valid_contract():
    raw = """
    {
      "incident_id": "INC-01",
      "summary": "180 rows missing.",
      "evidence_refs": ["EV-INC01-METRIC-1"],
      "likely_cause": "Hypothesis: connection reset.",
      "recommended_actions": ["Replay missing rows."],
      "risks": ["Duplicate rows if non-idempotent."],
      "confidence": "High"
    }
    """
    ok, parsed, err = validate_ai_response(raw, "INC-01")
    assert ok is True
    assert err is None
    assert parsed["confidence"] == "High"


def test_response_validator_rejects_malformed_json():
    ok, parsed, err = validate_ai_response("not valid json {{{", "INC-01")
    assert ok is False
    assert parsed is None
    assert "Malformed JSON" in err


def test_response_validator_blocks_destructive_sql():
    raw = '{"incident_id":"INC-01","summary":"bad","evidence_refs":[],"likely_cause":"x","recommended_actions":["DROP TABLE orders"],"risks":[],"confidence":"Low"}'
    ok, _, err = validate_ai_response(raw, "INC-01")
    assert ok is False
    assert "Safety filter" in err


def test_insufficient_evidence_returns_needs_investigation():
    diag = generate_fallback_diagnosis({"incident_id": "INC-99", "evidence_refs": [], "affected_stage": "ingest"})
    assert diag["confidence"] == "Needs Investigation"


def test_diagnosis_api_works_in_fallback_mode(client, auth_headers):
    resp = client.post("/api/ai/diagnose/INC-01?force_fallback=true", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "deterministic_fallback"
    assert body["incident_id"] == "INC-01"
    assert body["recovery_plan"]["actions"]
