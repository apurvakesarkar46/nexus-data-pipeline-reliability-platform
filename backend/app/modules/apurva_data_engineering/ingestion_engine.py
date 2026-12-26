"""Ingestion engine handling CSV/JSON loading, validation, staging, idempotency, and DB persistence."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd
from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    AuditLog,
    DataQualityResult,
    InventoryRecord,
    OrderRecord,
    PaymentRecord,
    PipelineLog,
    PipelineRun,
    PipelineTask,
)
from app.modules.apurva_data_engineering.batch_manager import (
    build_idempotency_key,
    check_existing_batch,
    compute_file_checksum,
    generate_batch_id,
    register_batch,
)
from app.modules.apurva_data_engineering.schema_validator import (
    detect_schema_drift,
    validate_order_rows,
)
from app.modules.apurva_data_engineering.staging_manager import (
    normalize_dataframe,
    write_to_staging,
)
import uuid


SUPPORTED_EXTENSIONS = {".csv", ".json"}


def load_input_file(file_path: Path) -> pd.DataFrame:
    """Load CSV or JSON into a DataFrame with understandable validation errors."""
    if not file_path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")
    ext = file_path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext}'. Supported types: {', '.join(sorted(SUPPORTED_EXTENSIONS))}."
        )
    if file_path.stat().st_size == 0:
        raise ValueError(f"Input file '{file_path.name}' is empty.")

    try:
        if ext == ".csv":
            df = pd.read_csv(file_path)
        else:
            raw_json = json.loads(file_path.read_text(encoding="utf-8"))
            if isinstance(raw_json, dict) and "records" in raw_json:
                raw_json = raw_json["records"]
            elif isinstance(raw_json, dict):
                raw_json = [raw_json]
            if not isinstance(raw_json, list):
                raise ValueError("JSON input must be a list of records or contain a 'records' array.")
            df = pd.DataFrame(raw_json)
    except Exception as exc:
        raise ValueError(f"Failed to parse '{file_path.name}': {exc}") from exc

    if df.empty or len(df.columns) == 0:
        raise ValueError(f"Input file '{file_path.name}' contains no data rows.")
    return df


def _write_audit(db: Session, username: str, event_type: str, batch_id: str, result: str) -> None:
    db.add(AuditLog(
        audit_id=f"AUD-{uuid.uuid4().hex[:8].upper()}",
        username=username,
        event_type=event_type,
        input_batch=batch_id,
        decision="INGESTED",
        result=result,
    ))
    db.commit()


def ingest_file(
    db: Session,
    *,
    file_path: Path,
    dataset_type: str,
    batch_id: Optional[str] = None,
    watermark_ts: str = "2026-12-25T23:59:59Z",
    ingested_by: str = "system",
    enforce_idempotency: bool = True,
    persist_orders_allow_duplicates: bool = False,
) -> Dict[str, Any]:
    """Ingest a CSV/JSON file into staging and SQLAlchemy DB while preserving raw input unchanged."""
    df_raw = load_input_file(file_path)
    checksum = compute_file_checksum(file_path)
    logical_bid = batch_id or generate_batch_id(dataset_type, seed_hint=f"{file_path.name}:{checksum[:12]}")
    idem_key = build_idempotency_key(dataset_type, checksum, batch_id)

    # A1: Idempotent batch registry check
    if enforce_idempotency:
        existing = check_existing_batch(db, idem_key)
        if existing:
            return {
                "status": "DUPLICATE_SKIPPED",
                "message": f"Batch already processed with matching checksum (idempotent skip).",
                "batch_id": existing.batch_id,
                "existing_row_count": existing.row_count,
                "checksum": checksum,
                "inserted_rows": 0,
            }

    df_norm = normalize_dataframe(df_raw, dataset_type)

    # Schema drift check (for contract-governed datasets)
    schema_report = None
    if dataset_type in ("orders", "payments", "inventory"):
        schema_report = detect_schema_drift(df_norm, dataset_type)

    staged_file, lineage_file = write_to_staging(
        df_norm, logical_bid, dataset_type, str(file_path), checksum, settings.DATA_STAGING_DIR
    )

    valid_count = len(df_norm)
    rejected_count = 0
    bad_samples: list[dict] = []
    inserted_rows = 0

    if dataset_type == "orders":
        if schema_report and schema_report["has_drift"]:
            rejected_count = len(df_norm)
            valid_count = 0
            status = "FAILED"
        else:
            validated, bad_samples = validate_order_rows(df_norm, watermark_ts=watermark_ts)
            valid_count = int(validated["is_valid"].sum())
            rejected_count = int((~validated["is_valid"]).sum())
            seen_ids = set()
            objs = []
            for _, row in validated.iterrows():
                oid = str(row.get("order_id", "")).strip()
                if not persist_orders_allow_duplicates and oid in seen_ids:
                    # Skip duplicate in strict mode (used in idempotency replay checks)
                    continue
                seen_ids.add(oid)
                qty = float(row["quantity"]) if pd.notna(row.get("quantity")) else 0.0
                price = float(row["unit_price"]) if pd.notna(row.get("unit_price")) else 0.0
                disc = float(row["discount"]) if pd.notna(row.get("discount")) else 0.0
                total = round(qty * price * (1.0 - disc), 2) if row["is_valid"] else 0.0
                objs.append(OrderRecord(
                    order_id=oid,
                    batch_id=logical_bid,
                    customer_id=str(row.get("customer_id", "")),
                    product_id=str(row.get("product_id", "")),
                    order_date=str(row.get("order_date", "")),
                    quantity=qty,
                    unit_price=price,
                    discount=disc,
                    total_amount=total,
                    source_system=str(row.get("source_system", "")),
                    is_valid=bool(row["is_valid"]),
                    is_late=bool(row["is_late"]),
                    validation_errors=str(row.get("validation_errors", "")),
                ))
            db.bulk_save_objects(objs)
            db.commit()
            inserted_rows = len(objs)
            status = "LOADED" if rejected_count == 0 else "STAGED"

    elif dataset_type == "payments":
        objs = []
        for _, row in df_norm.iterrows():
            amt = float(row["amount"]) if pd.notna(row.get("amount")) else 0.0
            st = str(row.get("payment_status", "PENDING")).upper()
            objs.append(PaymentRecord(
                payment_id=str(row.get("payment_id", "")),
                batch_id=logical_bid,
                order_id=str(row.get("order_id", "")),
                amount=amt,
                payment_status=st,
                payment_time=str(row.get("payment_time", "")),
                is_valid=(amt >= 0 and st in ("SUCCESS", "FAILED", "PENDING", "REFUNDED")),
            ))
        db.bulk_save_objects(objs)
        db.commit()
        inserted_rows = len(objs)
        status = "LOADED"

    elif dataset_type == "inventory":
        if schema_report and schema_report["has_drift"]:
            rejected_count = len(df_norm)
            valid_count = 0
            status = "FAILED"
        else:
            objs = []
            for _, row in df_norm.iterrows():
                objs.append(InventoryRecord(
                    batch_id=logical_bid,
                    product_id=str(row.get("product_id", "")),
                    snapshot_date=str(row.get("snapshot_date", "")),
                    available_quantity=int(row["available_quantity"]) if pd.notna(row.get("available_quantity")) else 0,
                    warehouse_id=str(row.get("warehouse_id", "")),
                ))
            db.bulk_save_objects(objs)
            db.commit()
            inserted_rows = len(objs)
            status = "LOADED"

    elif dataset_type == "pipeline_runs":
        criticality_map = {
            "orders_etl_daily": 5.0,
            "payments_reconciliation_daily": 5.0,
            "inventory_snapshot_hourly": 3.5,
            "delivery_events_stream": 3.0,
        }
        for _, row in df_norm.iterrows():
            rid = str(row["run_id"])
            if db.query(PipelineRun).filter(PipelineRun.run_id == rid).first():
                continue
            start_dt = pd.to_datetime(row["start_time"], utc=True, errors="coerce")
            end_dt = pd.to_datetime(row["end_time"], utc=True, errors="coerce")
            dur = float((end_dt - start_dt).total_seconds()) if pd.notna(start_dt) and pd.notna(end_dt) else 0.0
            pname = str(row["pipeline_name"])
            db.add(PipelineRun(
                run_id=rid,
                pipeline_name=pname,
                start_time=str(row["start_time"]),
                end_time=str(row["end_time"]),
                duration_seconds=max(0.0, dur),
                status=str(row["status"]).upper(),
                source_count=int(row["source_count"]),
                processed_count=int(row["processed_count"]),
                rejected_count=int(row["rejected_count"]),
                loaded_count=int(row["loaded_count"]),
                watermark_ts=watermark_ts,
                criticality=criticality_map.get(pname, 3.0),
            ))
            inserted_rows += 1
        db.commit()
        status = "LOADED"

    elif dataset_type == "pipeline_tasks":
        for _, row in df_norm.iterrows():
            rid = str(row["run_id"])
            tid = str(row["task_id"])
            if not db.query(PipelineRun).filter(PipelineRun.run_id == rid).first():
                continue
            if db.query(PipelineTask).filter(PipelineTask.run_id == rid, PipelineTask.task_id == tid).first():
                continue
            t_status = str(row["task_status"]).upper()
            db.add(PipelineTask(
                run_id=rid,
                task_id=tid,
                task_name=str(row["task_name"]),
                task_status=t_status,
                duration_seconds=float(row["duration_seconds"]),
                rows_read=int(row["rows_read"]),
                rows_written=int(row["rows_written"]),
            ))
            if t_status == "FAILED":
                run_obj = db.query(PipelineRun).filter(PipelineRun.run_id == rid).first()
                if run_obj:
                    run_obj.failure_stage = str(row["task_name"])
            inserted_rows += 1
        db.commit()
        status = "LOADED"

    elif dataset_type == "pipeline_logs":
        for _, row in df_norm.iterrows():
            rid = str(row["run_id"])
            if not db.query(PipelineRun).filter(PipelineRun.run_id == rid).first():
                continue
            db.add(PipelineLog(
                timestamp=str(row["timestamp"]),
                run_id=rid,
                stage=str(row["stage"]),
                severity=str(row["severity"]).upper(),
                error_code=str(row.get("error_code", "")),
                message=str(row["message"]),
            ))
            inserted_rows += 1
        db.commit()
        status = "LOADED"

    elif dataset_type == "data_quality":
        for _, row in df_norm.iterrows():
            rid = str(row["run_id"])
            if not db.query(PipelineRun).filter(PipelineRun.run_id == rid).first():
                continue
            db.add(DataQualityResult(
                run_id=rid,
                rule_name=str(row["rule_name"]),
                checked_count=int(row["checked_count"]),
                failed_count=int(row["failed_count"]),
                status=str(row["status"]).upper(),
            ))
            inserted_rows += 1
        db.commit()
        status = "LOADED"
    else:
        raise ValueError(f"Unknown dataset_type: {dataset_type}")

    batch = register_batch(
        db,
        batch_id=logical_bid,
        dataset_type=dataset_type,
        source_file=str(file_path),
        source_checksum=checksum,
        idempotency_key=idem_key,
        row_count=len(df_norm),
        valid_row_count=valid_count,
        rejected_row_count=rejected_count,
        staging_path=str(staged_file),
        status=status,
        watermark_ts=watermark_ts,
        ingested_by=ingested_by,
    )

    _write_audit(
        db,
        username=ingested_by,
        event_type="INGESTION",
        batch_id=batch.batch_id,
        result=f"Ingested {dataset_type} ({inserted_rows} inserted, {rejected_count} rejected, status={status})",
    )

    return {
        "status": status,
        "batch_id": batch.batch_id,
        "dataset_type": dataset_type,
        "source_file": str(file_path),
        "staging_file": str(staged_file),
        "lineage_file": str(lineage_file),
        "checksum": checksum,
        "row_count": len(df_norm),
        "inserted_rows": inserted_rows,
        "valid_row_count": valid_count,
        "rejected_row_count": rejected_count,
        "schema_drift": schema_report,
        "bad_samples": bad_samples,
    }
