"""Tests for Member 2 (Srawan) - All 6 incident detection rules, severity, and priority scoring."""
from __future__ import annotations

from app.models import Incident
from app.modules.srawan_observability.severity_engine import calculate_priority_score


def test_all_six_incidents_detected(test_db):
    ids = {i.incident_id for i in test_db.query(Incident).all()}
    assert ids == {"INC-01", "INC-02", "INC-03", "INC-04", "INC-05", "INC-06"}


def test_priority_scoring_formula_normalized():
    score, breakdown = calculate_priority_score(
        severity="Critical", affected_records=200, monetary_impact_usd=20000.0, pipeline_criticality=5.0
    )
    assert score == 100.0
    assert breakdown["normalized_score"] == 100.0
    assert "0.35*S_norm" in breakdown["formula"]


def test_incidents_api_returns_ranked_list_with_evidence(client, auth_headers):
    resp = client.get("/api/incidents", headers=auth_headers)
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 6
    scores = [x["priority_score"] for x in items]
    assert scores == sorted(scores, reverse=True)

    ev_resp = client.get(f"/api/incidents/{items[0]['incident_id']}/evidence", headers=auth_headers)
    assert ev_resp.status_code == 200
    assert ev_resp.json()["evidence_count"] >= 1
