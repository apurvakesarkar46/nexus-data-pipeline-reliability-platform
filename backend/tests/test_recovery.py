"""Tests for recovery simulations, before/after metrics, and raw file immutability."""
from __future__ import annotations

from app.config import settings
from app.modules.apurva_data_engineering.batch_manager import compute_file_checksum


def test_quarantine_and_deduplicate_simulations_with_scorecard(client, auth_headers):
    raw_file = settings.DATA_RAW_DIR / "orders_batch.csv"
    raw_hash_before = compute_file_checksum(raw_file)

    # 1. Approve & execute INC-06 quarantine_invalid_records
    ap1 = client.post("/api/recovery/approve", headers=auth_headers, json={
        "incident_id": "INC-06", "action_id": "ACT-INC-06-01",
        "reason": "Verified invalid rows exceed 3% threshold.", "preconditions_checked": True,
    })
    assert ap1.status_code == 200
    sim1 = client.post("/api/recovery/simulate", headers=auth_headers, json={
        "incident_id": "INC-06", "action_id": "ACT-INC-06-01",
    })
    assert sim1.status_code == 200
    d1 = sim1.json()
    assert d1["before_metrics"]["rejected_rows"] == 22
    assert d1["after_metrics"]["rejected_rows"] == 0
    assert d1["verification"]["scorecard"]["verdict"] == "Resolved"

    # 2. Approve & execute INC-02 deduplicate_staging_batch
    ap2 = client.post("/api/recovery/approve", headers=auth_headers, json={
        "incident_id": "INC-02", "action_id": "ACT-INC-02-01",
        "reason": "Verified duplicate order_id keys from retry.", "preconditions_checked": True,
    })
    assert ap2.status_code == 200
    sim2 = client.post("/api/recovery/simulate", headers=auth_headers, json={
        "incident_id": "INC-02", "action_id": "ACT-INC-02-01",
    })
    assert sim2.status_code == 200
    d2 = sim2.json()
    assert d2["before_metrics"]["duplicate_extra_rows"] == 18
    assert d2["after_metrics"]["duplicate_extra_rows"] == 0
    assert d2["verification"]["scorecard"]["verdict"] == "Resolved"

    # Raw input MUST remain byte-for-byte unchanged
    assert compute_file_checksum(raw_file) == raw_hash_before
