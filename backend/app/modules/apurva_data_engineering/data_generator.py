"""Deterministic synthetic retail data generator for NorthStar Retail Analytics.

Generates all required CSV datasets and six reproducible incident scenarios:
- INC-01: Partial pipeline load (500 read, 320 loaded, FAILED after load_target)
- INC-02: Duplicate batch after retry (duplicate order_id records injected)
- INC-03: Payment reconciliation mismatch (missing, duplicate, and mismatched payments)
- INC-04: Schema drift (renamed column, removed column, added column, type-changed column)
- INC-05: Late-arriving data (records with order_date before last successful watermark)
- INC-06: Data-quality threshold breach (invalid dates, missing FKs, negative quantities)
"""
from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List

import pandas as pd

SEED = 42
BASE_DATE = datetime(2026, 12, 25, 0, 0, 0, tzinfo=timezone.utc)
WATERMARK_TS = "2026-12-25T23:59:59Z"
PRODUCTS = [f"PROD-{i:03d}" for i in range(1, 51)]
CUSTOMERS = [f"CUST-{i:04d}" for i in range(1, 181)]
WAREHOUSES = ["WH-NORTH-01", "WH-SOUTH-02", "WH-WEST-03", "WH-EAST-04"]
SOURCES = ["web_store", "mobile_app", "pos_retail", "b2b_portal"]


def _generate_clean_orders(rng: random.Random, count: int = 500, start_index: int = 1, date_str: str = "2026-12-26") -> List[dict]:
    rows = []
    for i in range(start_index, start_index + count):
        qty = rng.randint(1, 6)
        unit_price = round(rng.uniform(14.99, 249.99), 2)
        discount = round(rng.choice([0.0, 0.0, 0.05, 0.10, 0.15]), 2)
        minute = rng.randint(0, 59)
        hour = rng.randint(0, 23)
        sec = rng.randint(0, 59)
        rows.append({
            "order_id": f"ORD-{i:05d}",
            "customer_id": rng.choice(CUSTOMERS),
            "product_id": rng.choice(PRODUCTS),
            "order_date": f"{date_str}T{hour:02d}:{minute:02d}:{sec:02d}Z",
            "quantity": qty,
            "unit_price": unit_price,
            "discount": discount,
            "source_system": rng.choice(SOURCES),
        })
    return rows


def _order_amount(order: dict) -> float:
    return round(float(order["quantity"]) * float(order["unit_price"]) * (1.0 - float(order["discount"])), 2)


def generate_all_datasets(output_dir: Path, seed: int = SEED) -> Dict[str, str]:
    """Generate all primary CSVs and 6 reproducible scenario packs under output_dir."""
    rng = random.Random(seed)
    output_dir = Path(output_dir)
    scenarios_dir = output_dir / "scenarios"
    output_dir.mkdir(parents=True, exist_ok=True)
    scenarios_dir.mkdir(parents=True, exist_ok=True)

    # 1. Core Orders Batch (540 total rows: 500 clean baseline + 40 scenario defects)
    clean_orders = _generate_clean_orders(rng, count=500, start_index=1, date_str="2026-12-26")

    # Inject 18 duplicate orders (simulating INC-02 retry duplicates)
    duplicate_orders = [dict(clean_orders[i]) for i in range(0, 18)]

    # Inject 12 late-arriving orders (before watermark 2026-12-25T23:59:59Z for INC-05)
    late_orders = []
    for i in range(501, 513):
        days_ago = rng.randint(2, 5)
        late_dt = BASE_DATE - timedelta(days=days_ago, hours=rng.randint(1, 18))
        late_orders.append({
            "order_id": f"ORD-{i:05d}",
            "customer_id": rng.choice(CUSTOMERS),
            "product_id": rng.choice(PRODUCTS),
            "order_date": late_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "quantity": rng.randint(1, 4),
            "unit_price": round(rng.uniform(25.0, 199.0), 2),
            "discount": 0.05,
            "source_system": "pos_retail",
        })

    # Inject 22 invalid quality rows for INC-06 (negative qty, invalid date, missing customer_id/product_id)
    dq_bad_orders = []
    for i in range(513, 521):  # 8 negative quantities
        dq_bad_orders.append({
            "order_id": f"ORD-{i:05d}",
            "customer_id": rng.choice(CUSTOMERS),
            "product_id": rng.choice(PRODUCTS),
            "order_date": "2026-12-26T10:15:00Z",
            "quantity": -rng.randint(1, 5),
            "unit_price": round(rng.uniform(20.0, 120.0), 2),
            "discount": 0.0,
            "source_system": "web_store",
        })
    for i in range(521, 528):  # 7 invalid dates
        dq_bad_orders.append({
            "order_id": f"ORD-{i:05d}",
            "customer_id": rng.choice(CUSTOMERS),
            "product_id": rng.choice(PRODUCTS),
            "order_date": "2026-13-45T99:00:00Z",
            "quantity": 2,
            "unit_price": round(rng.uniform(20.0, 120.0), 2),
            "discount": 0.0,
            "source_system": "mobile_app",
        })
    for i in range(528, 535):  # 7 missing foreign keys / invalid product ref
        dq_bad_orders.append({
            "order_id": f"ORD-{i:05d}",
            "customer_id": "",
            "product_id": f"PROD-INVALID-{i}",
            "order_date": "2026-12-26T11:20:00Z",
            "quantity": 1,
            "unit_price": round(rng.uniform(30.0, 90.0), 2),
            "discount": 0.0,
            "source_system": "b2b_portal",
        })

    all_orders = clean_orders + duplicate_orders + late_orders + dq_bad_orders
    orders_path = output_dir / "orders_batch.csv"
    pd.DataFrame(all_orders).to_csv(orders_path, index=False)

    # 2. Payments Batch (470+ rows with intentional INC-03 reconciliation mismatches)
    payments = []
    pay_idx = 1
    # 440 exact matching successful payments
    for ord_row in clean_orders[:440]:
        amt = _order_amount(ord_row)
        payments.append({
            "payment_id": f"PAY-{pay_idx:05d}",
            "order_id": ord_row["order_id"],
            "amount": amt,
            "payment_status": "SUCCESS",
            "payment_time": "2026-12-26T12:00:00Z",
        })
        pay_idx += 1
    # 20 mismatched amount payments (underpaid / fee deduction error)
    for ord_row in clean_orders[440:460]:
        amt = _order_amount(ord_row)
        mismatch_amt = round(max(1.0, amt - rng.uniform(15.0, 85.0)), 2)
        payments.append({
            "payment_id": f"PAY-{pay_idx:05d}",
            "order_id": ord_row["order_id"],
            "amount": mismatch_amt,
            "payment_status": "SUCCESS",
            "payment_time": "2026-12-26T12:30:00Z",
        })
        pay_idx += 1
    # 12 FAILED payments (missing successful settlement for those orders)
    for ord_row in clean_orders[460:472]:
        payments.append({
            "payment_id": f"PAY-{pay_idx:05d}",
            "order_id": ord_row["order_id"],
            "amount": _order_amount(ord_row),
            "payment_status": "FAILED",
            "payment_time": "2026-12-26T12:45:00Z",
        })
        pay_idx += 1
    # Remaining 28 orders (472..499) have NO payment row at all (missing payments)
    # 8 duplicate payment references (same order_id billed twice with SUCCESS)
    for ord_row in clean_orders[:8]:
        payments.append({
            "payment_id": f"PAY-{pay_idx:05d}",
            "order_id": ord_row["order_id"],
            "amount": _order_amount(ord_row),
            "payment_status": "SUCCESS",
            "payment_time": "2026-12-26T13:05:00Z",
        })
        pay_idx += 1

    payments_path = output_dir / "payments_batch.csv"
    pd.DataFrame(payments).to_csv(payments_path, index=False)

    # 3. Inventory Snapshot (200 rows across 50 products x 4 warehouses)
    inventory = []
    for prod in PRODUCTS:
        for wh in WAREHOUSES:
            inventory.append({
                "product_id": prod,
                "snapshot_date": "2026-12-26",
                "available_quantity": rng.randint(15, 450),
                "warehouse_id": wh,
            })
    inventory_path = output_dir / "inventory_snapshot.csv"
    pd.DataFrame(inventory).to_csv(inventory_path, index=False)

    # 4. Pipeline Runs (12 runs across 4 pipelines; 6 historical healthy + 6 incident runs)
    pipeline_runs = [
        {
            "run_id": "RUN-20261224-01", "pipeline_name": "orders_etl_daily",
            "start_time": "2026-12-24T01:00:00Z", "end_time": "2026-12-24T01:06:20Z",
            "status": "SUCCESS", "source_count": 480, "processed_count": 480, "rejected_count": 0, "loaded_count": 480,
        },
        {
            "run_id": "RUN-20261224-02", "pipeline_name": "payments_reconciliation_daily",
            "start_time": "2026-12-24T02:00:00Z", "end_time": "2026-12-24T02:04:10Z",
            "status": "SUCCESS", "source_count": 480, "processed_count": 480, "rejected_count": 0, "loaded_count": 480,
        },
        {
            "run_id": "RUN-20261224-03", "pipeline_name": "inventory_snapshot_hourly",
            "start_time": "2026-12-24T03:00:00Z", "end_time": "2026-12-24T03:01:45Z",
            "status": "SUCCESS", "source_count": 200, "processed_count": 200, "rejected_count": 0, "loaded_count": 200,
        },
        {
            "run_id": "RUN-20261225-01", "pipeline_name": "orders_etl_daily",
            "start_time": "2026-12-25T01:00:00Z", "end_time": "2026-12-25T01:05:55Z",
            "status": "SUCCESS", "source_count": 510, "processed_count": 510, "rejected_count": 0, "loaded_count": 510,
        },
        {
            "run_id": "RUN-20261225-02", "pipeline_name": "payments_reconciliation_daily",
            "start_time": "2026-12-25T02:00:00Z", "end_time": "2026-12-25T02:03:50Z",
            "status": "SUCCESS", "source_count": 510, "processed_count": 510, "rejected_count": 0, "loaded_count": 510,
        },
        {
            "run_id": "RUN-20261225-03", "pipeline_name": "inventory_snapshot_hourly",
            "start_time": "2026-12-25T03:00:00Z", "end_time": "2026-12-25T03:01:30Z",
            "status": "SUCCESS", "source_count": 200, "processed_count": 200, "rejected_count": 0, "loaded_count": 200,
        },
        # --- Incident runs (2026-12-26) ---
        {
            # INC-01: Partial pipeline load (500 read, only 320 loaded)
            "run_id": "RUN-INC01-PARTIAL", "pipeline_name": "orders_etl_daily",
            "start_time": "2026-12-26T01:00:00Z", "end_time": "2026-12-26T01:07:12Z",
            "status": "FAILED", "source_count": 500, "processed_count": 500, "rejected_count": 0, "loaded_count": 320,
        },
        {
            # INC-02: Duplicate batch after retry
            "run_id": "RUN-INC02-DUPLICATE", "pipeline_name": "orders_etl_daily",
            "start_time": "2026-12-26T01:30:00Z", "end_time": "2026-12-26T01:38:44Z",
            "status": "WARNING", "source_count": 500, "processed_count": 518, "rejected_count": 0, "loaded_count": 518,
        },
        {
            # INC-03: Payment reconciliation mismatch
            "run_id": "RUN-INC03-RECON", "pipeline_name": "payments_reconciliation_daily",
            "start_time": "2026-12-26T02:00:00Z", "end_time": "2026-12-26T02:05:18Z",
            "status": "WARNING", "source_count": 500, "processed_count": 480, "rejected_count": 12, "loaded_count": 468,
        },
        {
            # INC-04: Schema drift
            "run_id": "RUN-INC04-SCHEMA", "pipeline_name": "inventory_snapshot_hourly",
            "start_time": "2026-12-26T02:30:00Z", "end_time": "2026-12-26T02:31:15Z",
            "status": "FAILED", "source_count": 200, "processed_count": 200, "rejected_count": 200, "loaded_count": 0,
        },
        {
            # INC-05: Late-arriving data
            "run_id": "RUN-INC05-LATE", "pipeline_name": "delivery_events_stream",
            "start_time": "2026-12-26T03:00:00Z", "end_time": "2026-12-26T03:04:02Z",
            "status": "WARNING", "source_count": 512, "processed_count": 512, "rejected_count": 0, "loaded_count": 500,
        },
        {
            # INC-06: Data quality threshold breach
            "run_id": "RUN-INC06-QUALITY", "pipeline_name": "orders_etl_daily",
            "start_time": "2026-12-26T03:30:00Z", "end_time": "2026-12-26T03:36:40Z",
            "status": "WARNING", "source_count": 522, "processed_count": 522, "rejected_count": 22, "loaded_count": 500,
        },
    ]
    runs_path = output_dir / "pipeline_runs.csv"
    pd.DataFrame(pipeline_runs).to_csv(runs_path, index=False)

    # 5. Pipeline Tasks
    tasks = []
    for r in pipeline_runs:
        rid = r["run_id"]
        sc = r["source_count"]
        lc = r["loaded_count"]
        if rid == "RUN-INC01-PARTIAL":
            tasks.extend([
                {"run_id": rid, "task_id": f"{rid}-T1", "task_name": "ingest", "task_status": "SUCCESS", "duration_seconds": 42.1, "rows_read": sc, "rows_written": sc},
                {"run_id": rid, "task_id": f"{rid}-T2", "task_name": "schema_validate", "task_status": "SUCCESS", "duration_seconds": 18.5, "rows_read": sc, "rows_written": sc},
                {"run_id": rid, "task_id": f"{rid}-T3", "task_name": "normalize_stage", "task_status": "SUCCESS", "duration_seconds": 64.0, "rows_read": sc, "rows_written": sc},
                {"run_id": rid, "task_id": f"{rid}-T4", "task_name": "dq_check", "task_status": "SUCCESS", "duration_seconds": 29.3, "rows_read": sc, "rows_written": sc},
                {"run_id": rid, "task_id": f"{rid}-T5", "task_name": "load_target", "task_status": "FAILED", "duration_seconds": 278.1, "rows_read": sc, "rows_written": 320},
                {"run_id": rid, "task_id": f"{rid}-T6", "task_name": "reconcile_payments", "task_status": "SKIPPED", "duration_seconds": 0.0, "rows_read": 0, "rows_written": 0},
                {"run_id": rid, "task_id": f"{rid}-T7", "task_name": "publish_dashboard", "task_status": "SKIPPED", "duration_seconds": 0.0, "rows_read": 0, "rows_written": 0},
            ])
        elif rid == "RUN-INC04-SCHEMA":
            tasks.extend([
                {"run_id": rid, "task_id": f"{rid}-T1", "task_name": "ingest", "task_status": "SUCCESS", "duration_seconds": 25.0, "rows_read": sc, "rows_written": sc},
                {"run_id": rid, "task_id": f"{rid}-T2", "task_name": "schema_validate", "task_status": "FAILED", "duration_seconds": 11.4, "rows_read": sc, "rows_written": 0},
                {"run_id": rid, "task_id": f"{rid}-T3", "task_name": "normalize_stage", "task_status": "SKIPPED", "duration_seconds": 0.0, "rows_read": 0, "rows_written": 0},
                {"run_id": rid, "task_id": f"{rid}-T4", "task_name": "load_target", "task_status": "SKIPPED", "duration_seconds": 0.0, "rows_read": 0, "rows_written": 0},
            ])
        else:
            st = "WARNING" if r["status"] == "WARNING" else "SUCCESS"
            tasks.extend([
                {"run_id": rid, "task_id": f"{rid}-T1", "task_name": "ingest", "task_status": "SUCCESS", "duration_seconds": 32.0, "rows_read": sc, "rows_written": sc},
                {"run_id": rid, "task_id": f"{rid}-T2", "task_name": "schema_validate", "task_status": "SUCCESS", "duration_seconds": 14.2, "rows_read": sc, "rows_written": sc},
                {"run_id": rid, "task_id": f"{rid}-T3", "task_name": "normalize_stage", "task_status": st if rid in ("RUN-INC02-DUPLICATE", "RUN-INC05-LATE") else "SUCCESS", "duration_seconds": 48.6, "rows_read": sc, "rows_written": r["processed_count"]},
                {"run_id": rid, "task_id": f"{rid}-T4", "task_name": "dq_check", "task_status": "WARNING" if rid == "RUN-INC06-QUALITY" else "SUCCESS", "duration_seconds": 21.8, "rows_read": r["processed_count"], "rows_written": lc},
                {"run_id": rid, "task_id": f"{rid}-T5", "task_name": "load_target", "task_status": st, "duration_seconds": 95.4, "rows_read": lc, "rows_written": lc},
            ])
    tasks_path = output_dir / "pipeline_tasks.csv"
    pd.DataFrame(tasks).to_csv(tasks_path, index=False)

    # 6. Pipeline Logs
    logs = [
        {"timestamp": "2026-12-26T01:02:10Z", "run_id": "RUN-INC01-PARTIAL", "stage": "ingest", "severity": "INFO", "error_code": "", "message": "Read 500 records from orders_batch.csv into staging successfully."},
        {"timestamp": "2026-12-26T01:07:12Z", "run_id": "RUN-INC01-PARTIAL", "stage": "load_target", "severity": "CRITICAL", "error_code": "DB_CONN_RESET", "message": "Target DB write interrupted at row 320/500: connection reset by peer. 180 rows missing; partial batch committed."},
        {"timestamp": "2026-12-26T01:33:05Z", "run_id": "RUN-INC02-DUPLICATE", "stage": "normalize_stage", "severity": "WARNING", "error_code": "RETRY_TIMEOUT", "message": "Upstream timeout triggered automatic retry #1 for batch BATCH-ORD-20261226-01 without idempotency key check."},
        {"timestamp": "2026-12-26T01:38:44Z", "run_id": "RUN-INC02-DUPLICATE", "stage": "load_target", "severity": "ERROR", "error_code": "DUP_BUSINESS_KEY", "message": "Detected 18 duplicate order_id keys in staging batch after retry replay."},
        {"timestamp": "2026-12-26T02:04:40Z", "run_id": "RUN-INC03-RECON", "stage": "match_orders", "severity": "ERROR", "error_code": "PAY_RECON_MISMATCH", "message": "Payment reconciliation mismatch: 500 expected paid orders vs 460 unique settled payments (28 missing, 12 failed, 20 amount mismatches, 8 duplicate payments)."},
        {"timestamp": "2026-12-26T02:31:15Z", "run_id": "RUN-INC04-SCHEMA", "stage": "schema_validate", "severity": "CRITICAL", "error_code": "SCHEMA_DRIFT_ERR", "message": "Schema contract mismatch on orders_drifted.csv: column 'product_id' renamed to 'sku_id', 'unit_price' type changed float->string, 'discount' removed, 'promo_code' added."},
        {"timestamp": "2026-12-26T03:02:18Z", "run_id": "RUN-INC05-LATE", "stage": "watermark_check", "severity": "WARNING", "error_code": "LATE_DATA_DETECTED", "message": "12 records contain order_date earlier than last successful watermark 2026-12-25T23:59:59Z."},
        {"timestamp": "2026-12-26T03:35:00Z", "run_id": "RUN-INC06-QUALITY", "stage": "dq_check", "severity": "ERROR", "error_code": "DQ_THRESHOLD_BREACH", "message": "Data quality failure rate 4.21% (22/522) exceeds configured threshold 3.00%: 8 negative quantities, 7 invalid dates, 7 missing customer/product FKs."},
        {"timestamp": "2026-12-25T01:05:55Z", "run_id": "RUN-20261225-01", "stage": "publish_dashboard", "severity": "INFO", "error_code": "", "message": "Daily orders ETL completed cleanly: 510/510 loaded."},
    ]
    logs_path = output_dir / "pipeline_logs.csv"
    pd.DataFrame(logs).to_csv(logs_path, index=False)

    # 7. Data Quality Results
    dq_results = [
        {"run_id": "RUN-20261225-01", "rule_name": "not_null_primary_keys", "checked_count": 510, "failed_count": 0, "status": "PASS"},
        {"run_id": "RUN-20261225-01", "rule_name": "positive_quantity", "checked_count": 510, "failed_count": 0, "status": "PASS"},
        {"run_id": "RUN-INC01-PARTIAL", "rule_name": "row_count_completeness", "checked_count": 500, "failed_count": 180, "status": "FAIL"},
        {"run_id": "RUN-INC02-DUPLICATE", "rule_name": "unique_order_id", "checked_count": 518, "failed_count": 18, "status": "FAIL"},
        {"run_id": "RUN-INC03-RECON", "rule_name": "payment_amount_reconciliation", "checked_count": 500, "failed_count": 60, "status": "FAIL"},
        {"run_id": "RUN-INC04-SCHEMA", "rule_name": "schema_contract_compliance", "checked_count": 8, "failed_count": 4, "status": "FAIL"},
        {"run_id": "RUN-INC05-LATE", "rule_name": "watermark_freshness_check", "checked_count": 512, "failed_count": 12, "status": "WARNING"},
        {"run_id": "RUN-INC06-QUALITY", "rule_name": "positive_quantity", "checked_count": 522, "failed_count": 8, "status": "FAIL"},
        {"run_id": "RUN-INC06-QUALITY", "rule_name": "valid_iso_order_date", "checked_count": 522, "failed_count": 7, "status": "FAIL"},
        {"run_id": "RUN-INC06-QUALITY", "rule_name": "valid_customer_product_fk", "checked_count": 522, "failed_count": 7, "status": "FAIL"},
    ]
    dq_path = output_dir / "data_quality_results.csv"
    pd.DataFrame(dq_results).to_csv(dq_path, index=False)

    # 8. Separate Reproducible Incident Scenario Packs (INC-01 .. INC-06)
    # INC-01: partial load CSV
    pd.DataFrame(clean_orders).to_csv(scenarios_dir / "inc01_partial_source_500.csv", index=False)
    pd.DataFrame(clean_orders[:320]).to_csv(scenarios_dir / "inc01_partial_loaded_320.csv", index=False)

    # INC-02: duplicate batch CSV
    pd.DataFrame(clean_orders[:100] + clean_orders[:18]).to_csv(scenarios_dir / "inc02_duplicate_batch.csv", index=False)

    # INC-03: payment mismatch subset
    pd.DataFrame(payments).to_csv(scenarios_dir / "inc03_payments_mismatch.csv", index=False)

    # INC-04: schema drift CSV (renamed product_id->sku_id, removed discount, added promo_code, unit_price->string)
    drifted_rows = []
    for row in clean_orders[:30]:
        drifted_rows.append({
            "order_id": row["order_id"],
            "customer_id": row["customer_id"],
            "sku_id": row["product_id"],                  # renamed from product_id
            "order_date": row["order_date"],
            "quantity": row["quantity"],
            "unit_price": f"${row['unit_price']}",        # type changed float -> string
            "source_system": row["source_system"],
            "promo_code": "WINTER26",                     # added column
            # removed: discount
        })
    pd.DataFrame(drifted_rows).to_csv(scenarios_dir / "inc04_orders_schema_drift.csv", index=False)

    # INC-05: late-arriving data CSV
    pd.DataFrame(clean_orders[:20] + late_orders).to_csv(scenarios_dir / "inc05_late_arriving_orders.csv", index=False)

    # INC-06: data quality breach CSV
    pd.DataFrame(clean_orders[:80] + dq_bad_orders).to_csv(scenarios_dir / "inc06_dq_breach_orders.csv", index=False)

    # Expected detection results manifest
    manifest = {
        "seed": seed,
        "watermark_ts": WATERMARK_TS,
        "generated_counts": {
            "orders_total": len(all_orders),
            "orders_clean": len(clean_orders),
            "orders_duplicate": len(duplicate_orders),
            "orders_late": len(late_orders),
            "orders_dq_invalid": len(dq_bad_orders),
            "payments_total": len(payments),
            "inventory_total": len(inventory),
            "pipeline_runs": len(pipeline_runs),
            "pipeline_tasks": len(tasks),
            "pipeline_logs": len(logs),
            "data_quality_results": len(dq_results),
        },
        "expected_incidents": {
            "INC-01": {"category": "PARTIAL_LOAD", "expected_severity": "Critical", "missing_rows": 180},
            "INC-02": {"category": "DUPLICATE_BATCH", "expected_severity": "High", "duplicate_keys": 18},
            "INC-03": {"category": "PAYMENT_MISMATCH", "expected_severity": "Critical", "missing_payments": 28, "failed_payments": 12, "amount_mismatches": 20, "duplicate_payments": 8},
            "INC-04": {"category": "SCHEMA_DRIFT", "expected_severity": "Critical", "added": ["promo_code"], "removed": ["discount"], "renamed": {"product_id": "sku_id"}, "type_changed": ["unit_price"]},
            "INC-05": {"category": "LATE_ARRIVING_DATA", "expected_severity": "Medium", "late_rows": 12},
            "INC-06": {"category": "DQ_THRESHOLD_BREACH", "expected_severity": "High", "failed_rows": 22},
        },
    }
    manifest_path = scenarios_dir / "expected_detection_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    return {
        "orders": str(orders_path),
        "payments": str(payments_path),
        "inventory": str(inventory_path),
        "pipeline_runs": str(runs_path),
        "pipeline_tasks": str(tasks_path),
        "pipeline_logs": str(logs_path),
        "data_quality_results": str(dq_path),
        "manifest": str(manifest_path),
    }


if __name__ == "__main__":
    default_out = Path(__file__).resolve().parents[4] / "data" / "raw"
    result = generate_all_datasets(default_out)
    print(json.dumps(result, indent=2))
