"""Tests for authentication, protected routes, and human approval gate."""
from __future__ import annotations


def test_protected_endpoint_requires_jwt(client):
    resp = client.get("/api/incidents")
    assert resp.status_code == 401


def test_unapproved_recovery_is_blocked(client, auth_headers):
    resp = client.post("/api/recovery/simulate", headers=auth_headers, json={
        "incident_id": "INC-06", "action_id": "ACT-INC-06-01",
    })
    assert resp.status_code == 403
    assert "Human approval gate blocked" in resp.json()["detail"]


def test_rejected_action_cannot_execute_and_is_audited(client, auth_headers):
    rej = client.post("/api/recovery/reject", headers=auth_headers, json={
        "incident_id": "INC-01", "action_id": "ACT-INC-01-01",
        "reason": "Need additional DB connection check before replay.", "preconditions_checked": True,
    })
    assert rej.status_code == 200
    sim = client.post("/api/recovery/simulate", headers=auth_headers, json={
        "incident_id": "INC-01", "action_id": "ACT-INC-01-01",
    })
    assert sim.status_code == 403

    aud = client.get("/api/audit/INC-01", headers=auth_headers)
    assert aud.status_code == 200
    assert any(entry["event_type"] == "REJECTION" and entry["decision"] == "REJECTED" for entry in aud.json())
