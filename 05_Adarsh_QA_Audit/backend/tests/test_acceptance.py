"""All 8 Mandatory Day 06 Technical Acceptance Tests (TEST-01 .. TEST-08)."""
from __future__ import annotations

from app.config import settings
from app.models import OrderRecord
from app.modules.apurva_data_engineering.ingestion_engine import ingest_file, load_input_file
from app.modules.apurva_data_engineering.schema_validator import detect_schema_drift
from app.modules.srawan_observability.reconciliation_engine import reconcile_orders_and_payments


def test_01_idempotent_batch_replay_no_duplicates(test_db):
    """TEST 01: Replay the same batch twice; prove duplicate business records are not inserted."""
    clean_file = settings.DATA_RAW_DIR / "scenarios" / "inc01_partial_loaded_320.csv"
    first = ingest_file(
        test_db, file_path=clean_file, dataset_type="orders",
        batch_id="BATCH-IDEM-01", ingested_by="pytest", enforce_idempotency=True,
    )
    count_after_first = test_db.query(OrderRecord).filter(OrderRecord.batch_id == "BATCH-IDEM-01").count()
    second = ingest_file(
        test_db, file_path=clean_file, dataset_type="orders",
        batch_id="BATCH-IDEM-01", ingested_by="pytest", enforce_idempotency=True,
    )
    count_after_second = test_db.query(OrderRecord).filter(OrderRecord.batch_id == "BATCH-IDEM-01").count()

    assert first["inserted_rows"] == 320
    assert second["status"] == "DUPLICATE_SKIPPED"
    assert second["inserted_rows"] == 0
    assert count_after_first == count_after_second == 320


def test_02_partial_load_safe_staging_recovery(client, auth_headers):
    """TEST 02: Simulate partial load (500 read, 320 loaded) and demonstrate safe staging replay."""
    ap = client.post("/api/recovery/approve", headers=auth_headers, json={
        "incident_id": "INC-01", "action_id": "ACT-INC-01-01",
        "reason": "Approved safe partial batch replay.", "preconditions_checked": True,
    })
    assert ap.status_code == 200
    sim = client.post("/api/recovery/simulate", headers=auth_headers, json={
        "incident_id": "INC-01", "action_id": "ACT-INC-01-01",
    })
    assert sim.status_code == 200
    body = sim.json()
    assert body["before_metrics"]["run_loaded_count"] == 320
    assert body["after_metrics"]["run_loaded_count"] == 500
    assert body["result_summary"]["replayed_missing_rows"] == 180
    assert body["verification"]["scorecard"]["verdict"] == "Resolved"


def test_03_schema_drift_detected():
    """TEST 03: Introduce schema change and detect added, removed, renamed, and type-changed fields."""
    drift_df = load_input_file(settings.DATA_RAW_DIR / "scenarios" / "inc04_orders_schema_drift.csv")
    report = detect_schema_drift(drift_df, "orders")
    assert report["has_drift"] is True
    assert report["added_columns"] == ["promo_code"]
    assert report["removed_columns"] == ["discount"]
    assert report["renamed_columns"] == {"product_id": "sku_id"}
    assert [c["column"] for c in report["type_changed_columns"]] == ["unit_price"]


def test_04_payment_reconciliation_exact_variance(test_db):
    """TEST 04: Payment mismatch calculates exact missing, duplicate, mismatched refs & USD variance."""
    recon = reconcile_orders_and_payments(test_db)
    assert recon["missing_payment_count"] == 28
    assert recon["failed_payment_count"] == 12
    assert recon["mismatched_amount_count"] == 20
    assert recon["duplicate_payment_extra_rows"] == 8
    assert recon["monetary_variance_usd"] > 0


def test_05_late_arriving_data_watermark_and_backfill(client, auth_headers):
    """TEST 05: Late-arriving records detected before watermark and handled via controlled backfill."""
    inc5 = client.get("/api/incidents/INC-05", headers=auth_headers).json()
    assert inc5["business_impact"]["delayed_records"] == 12

    client.post("/api/recovery/approve", headers=auth_headers, json={
        "incident_id": "INC-05", "action_id": "ACT-INC-05-01",
        "reason": "Approved controlled watermark backfill.", "preconditions_checked": True,
    })
    sim = client.post("/api/recovery/simulate", headers=auth_headers, json={
        "incident_id": "INC-05", "action_id": "ACT-INC-05-01",
    })
    assert sim.status_code == 200
    assert sim.json()["before_metrics"]["late_records"] == 12
    assert sim.json()["after_metrics"]["late_records"] == 0
    assert sim.json()["verification"]["scorecard"]["verdict"] == "Resolved"


def test_06_two_approved_recovery_simulations_before_after(client, auth_headers):
    """TEST 06: Perform two approved recovery simulations and compare before-and-after metrics."""
    for inc_id, act_id, key in [
        ("INC-06", "ACT-INC-06-01", "rejected_rows"),
        ("INC-02", "ACT-INC-02-01", "duplicate_extra_rows"),
    ]:
        client.post("/api/recovery/approve", headers=auth_headers, json={
            "incident_id": inc_id, "action_id": act_id,
            "reason": f"Approved {inc_id} recovery.", "preconditions_checked": True,
        })
        sim = client.post("/api/recovery/simulate", headers=auth_headers, json={
            "incident_id": inc_id, "action_id": act_id,
        }).json()
        assert sim["before_metrics"][key] > 0
        assert sim["after_metrics"][key] == 0
        assert sim["verification"]["scorecard"]["resolution_percentage"] == 100.0


def test_07_ai_disabled_deterministic_pipeline_continues(client, auth_headers):
    """TEST 07: Disable AI service; prove deterministic monitoring & detection still work."""
    health = client.get("/api/health").json()
    assert health["ai_status"]["active_mode"] == "deterministic_fallback"
    detect = client.post("/api/incidents/detect", headers=auth_headers)
    assert detect.status_code == 200
    assert detect.json()["incidents_detected"] == 6
    dash = client.get("/api/dashboard/summary", headers=auth_headers)
    assert dash.status_code == 200
    assert dash.json()["total_incidents"] == 6


def test_08_unapproved_or_rejected_action_cannot_execute(client, auth_headers):
    """TEST 08: Reject action / require human approval; prove unapproved actions cannot execute."""
    blocked = client.post("/api/recovery/simulate", headers=auth_headers, json={
        "incident_id": "INC-04", "action_id": "ACT-INC-04-01",
    })
    assert blocked.status_code == 403
    client.post("/api/recovery/reject", headers=auth_headers, json={
        "incident_id": "INC-04", "action_id": "ACT-INC-04-01",
        "reason": "Rejecting until upstream confirms schema v2.", "preconditions_checked": True,
    })
    still_blocked = client.post("/api/recovery/simulate", headers=auth_headers, json={
        "incident_id": "INC-04", "action_id": "ACT-INC-04-01",
    })
    assert still_blocked.status_code == 403
