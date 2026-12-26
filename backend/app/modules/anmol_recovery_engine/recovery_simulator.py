"""Safe, local, reversible recovery simulator (strictly allowlisted & human-approved).

Never modifies original raw files under data/raw/.
Always writes artifacts into separate data/recovery/ location.
Supports all 6 recovery operations:
1. quarantine_invalid_records
2. deduplicate_staging_batch
3. partial_batch_replay
4. late_data_backfill
5. schema_contract_alignment
6. payment_reconciliation_flag
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import pandas as pd
from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    ApprovalRecord,
    AuditLog,
    Incident,
    OrderRecord,
    PipelineRun,
    RecoveryAction,
    RecoveryExecution,
)
from app.modules.apurva_data_engineering.schema_validator import detect_schema_drift
from app.modules.srawan_observability.duplicate_detector import detect_duplicate_orders
from app.modules.srawan_observability.quality_engine import evaluate_order_quality
from app.modules.srawan_observability.reconciliation_engine import reconcile_orders_and_payments


def _snapshot_metrics(db: Session, incident: Incident) -> Dict[str, Any]:
    dup = detect_duplicate_orders(db)
    dq = evaluate_order_quality(db)
    recon = reconcile_orders_and_payments(db)
    late_count = db.query(OrderRecord).filter(
        OrderRecord.is_late.is_(True), OrderRecord.is_quarantined.is_(False)
    ).count()
    quarantined_count = db.query(OrderRecord).filter(OrderRecord.is_quarantined.is_(True)).count()

    run_loaded = None
    run_source = None
    run_status = None
    if incident.run_id:
        run_obj = db.query(PipelineRun).filter(PipelineRun.run_id == incident.run_id).first()
        if run_obj:
            run_loaded = run_obj.loaded_count
            run_source = run_obj.source_count
            run_status = run_obj.status

    failed_count = dq["invalid_count"]
    if incident.category == "DUPLICATE_BATCH":
        failed_count = dup["duplicate_extra_rows"]
    elif incident.category == "PARTIAL_LOAD" and run_source is not None and run_loaded is not None:
        failed_count = max(0, run_source - run_loaded)
    elif incident.category == "PAYMENT_MISMATCH":
        failed_count = (
            recon["missing_payment_count"]
            + recon["failed_payment_count"]
            + recon["mismatched_amount_count"]
            + recon["duplicate_payment_extra_rows"]
        )
    elif incident.category == "LATE_ARRIVING_DATA":
        failed_count = late_count
    elif incident.category == "SCHEMA_DRIFT":
        failed_count = int((incident.business_impact or {}).get("drift_count", 0))

    return {
        "failed_count": failed_count,
        "rejected_rows": dq["invalid_count"],
        "duplicate_extra_rows": dup["duplicate_extra_rows"],
        "dq_failure_pct": dq["failure_percentage"],
        "late_records": late_count,
        "quarantined_records": quarantined_count,
        "reconciliation_variance_usd": recon["monetary_variance_usd"],
        "missing_payments": recon["missing_payment_count"],
        "run_source_count": run_source,
        "run_loaded_count": run_loaded,
        "processing_status": run_status or incident.status,
    }


def execute_approved_recovery(
    db: Session,
    *,
    incident_id: str,
    action_id: str,
    executed_by: str,
    user_id: int | None = None,
) -> Dict[str, Any]:
    """Execute ONLY an explicitly approved, allowlisted local reversible recovery simulation."""
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not incident:
        raise ValueError(f"Incident '{incident_id}' not found.")

    action = db.query(RecoveryAction).filter(
        RecoveryAction.action_id == action_id, RecoveryAction.incident_id == incident_id
    ).first()
    if not action:
        raise ValueError(f"Recovery action '{action_id}' not found for incident '{incident_id}'.")

    # Safety Gate 1: Allowlist check
    if action.operation_key not in settings.ALLOWED_RECOVERY_ACTIONS:
        raise PermissionError(f"Action operation '{action.operation_key}' is NOT in the safety allowlist.")

    # Safety Gate 2: Explicit human approval required
    approval = (
        db.query(ApprovalRecord)
        .filter(
            ApprovalRecord.action_id == action_id,
            ApprovalRecord.incident_id == incident_id,
        )
        .order_by(ApprovalRecord.decided_at.desc())
        .first()
    )
    if action.requires_approval and (not approval or approval.decision != "APPROVED"):
        raise PermissionError(
            f"Human approval gate blocked execution: action '{action_id}' has not been APPROVED (latest={approval.decision if approval else 'NONE'})."
        )

    before_metrics = _snapshot_metrics(db, incident)
    recovery_root = settings.DATA_RECOVERY_DIR
    recovery_root.mkdir(parents=True, exist_ok=True)
    ts_tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    op_key = action.operation_key
    output_location = ""
    result_summary: Dict[str, Any] = {"operation": op_key, "raw_files_modified": False}

    # --- Execute local reversible simulation ---
    if op_key == "quarantine_invalid_records":
        invalid_rows = db.query(OrderRecord).filter(
            OrderRecord.is_valid.is_(False), OrderRecord.is_quarantined.is_(False)
        ).all()
        q_dir = recovery_root / "quarantine"
        q_dir.mkdir(parents=True, exist_ok=True)
        q_file = q_dir / f"quarantined_invalid_{ts_tag}.csv"
        records_dump = [
            {
                "id": r.id, "order_id": r.order_id, "batch_id": r.batch_id,
                "customer_id": r.customer_id, "product_id": r.product_id,
                "order_date": r.order_date, "quantity": r.quantity,
                "validation_errors": r.validation_errors,
            }
            for r in invalid_rows
        ]
        pd.DataFrame(records_dump).to_csv(q_file, index=False)
        for r in invalid_rows:
            r.is_quarantined = True
        db.commit()
        output_location = str(q_file)
        result_summary.update({
            "quarantined_count": len(invalid_rows),
            "quarantine_file": str(q_file),
            "message": f"Safely quarantined {len(invalid_rows)} invalid rows into separate recovery file.",
        })

    elif op_key == "deduplicate_staging_batch":
        active_orders = db.query(OrderRecord).filter(
            OrderRecord.is_quarantined.is_(False)
        ).order_by(OrderRecord.id.asc()).all()
        seen_keys = set()
        dup_rows = []
        for r in active_orders:
            if r.order_id in seen_keys:
                dup_rows.append(r)
            else:
                seen_keys.add(r.order_id)
        d_dir = recovery_root / "deduplicated"
        d_dir.mkdir(parents=True, exist_ok=True)
        d_file = d_dir / f"removed_duplicates_{ts_tag}.csv"
        pd.DataFrame([
            {"id": r.id, "order_id": r.order_id, "batch_id": r.batch_id, "total_amount": r.total_amount}
            for r in dup_rows
        ]).to_csv(d_file, index=False)
        for r in dup_rows:
            r.is_quarantined = True
            r.validation_errors = (r.validation_errors + "," if r.validation_errors else "") + "quarantined_duplicate_key"
        db.commit()
        output_location = str(d_file)
        result_summary.update({
            "deduplicated_count": len(dup_rows),
            "unique_keys_retained": len(seen_keys),
            "removed_duplicates_file": str(d_file),
            "message": f"Quarantined {len(dup_rows)} duplicate order_id rows; retained {len(seen_keys)} unique business keys.",
        })

    elif op_key == "partial_batch_replay":
        src_500 = settings.DATA_RAW_DIR / "scenarios" / "inc01_partial_source_500.csv"
        loaded_320 = settings.DATA_RAW_DIR / "scenarios" / "inc01_partial_loaded_320.csv"
        df_src = pd.read_csv(src_500)
        df_loaded = pd.read_csv(loaded_320)
        existing_ids = set(df_loaded["order_id"].astype(str))
        missing_df = df_src[~df_src["order_id"].astype(str).isin(existing_ids)]
        merged_df = pd.concat([df_loaded, missing_df], ignore_index=True).drop_duplicates(subset=["order_id"], keep="first")

        r_dir = recovery_root / "partial_replay"
        r_dir.mkdir(parents=True, exist_ok=True)
        out_file = r_dir / f"recovered_orders_500_{ts_tag}.csv"
        merged_df.to_csv(out_file, index=False)

        if incident.run_id:
            run_obj = db.query(PipelineRun).filter(PipelineRun.run_id == incident.run_id).first()
            if run_obj:
                run_obj.loaded_count = len(merged_df)
                run_obj.status = "SUCCESS"
                db.commit()

        output_location = str(out_file)
        result_summary.update({
            "previously_loaded": len(df_loaded),
            "replayed_missing_rows": len(missing_df),
            "final_unique_rows": len(merged_df),
            "recovery_file": str(out_file),
            "message": f"Replayed {len(missing_df)} missing rows into recovery output ({len(merged_df)}/500 unique).",
        })

    elif op_key == "late_data_backfill":
        late_rows = db.query(OrderRecord).filter(
            OrderRecord.is_late.is_(True), OrderRecord.is_quarantined.is_(False)
        ).all()
        b_dir = recovery_root / "backfill"
        b_dir.mkdir(parents=True, exist_ok=True)
        b_file = b_dir / f"late_backfill_{ts_tag}.csv"
        pd.DataFrame([
            {
                "order_id": r.order_id, "order_date": r.order_date,
                "product_id": r.product_id, "total_amount": r.total_amount, "batch_id": r.batch_id,
            }
            for r in late_rows
        ]).to_csv(b_file, index=False)
        for r in late_rows:
            r.is_late = False
        db.commit()
        output_location = str(b_file)
        result_summary.update({
            "backfilled_count": len(late_rows),
            "backfill_file": str(b_file),
            "message": f"Backfilled {len(late_rows)} late-arriving records into incremental recovery partition.",
        })

    elif op_key == "schema_contract_alignment":
        drifted_path = settings.DATA_RAW_DIR / "scenarios" / "inc04_orders_schema_drift.csv"
        df = pd.read_csv(drifted_path)
        aligned = df.copy()
        if "sku_id" in aligned.columns and "product_id" not in aligned.columns:
            aligned = aligned.rename(columns={"sku_id": "product_id"})
        if "unit_price" in aligned.columns:
            aligned["unit_price"] = aligned["unit_price"].astype(str).str.replace(r"[^0-9.]", "", regex=True).astype(float)
        if "discount" not in aligned.columns:
            aligned["discount"] = 0.0
        target_cols = ["order_id", "customer_id", "product_id", "order_date", "quantity", "unit_price", "discount", "source_system"]
        aligned = aligned[target_cols]
        post_check = detect_schema_drift(aligned, "orders")

        s_dir = recovery_root / "schema_aligned"
        s_dir.mkdir(parents=True, exist_ok=True)
        s_file = s_dir / f"orders_aligned_{ts_tag}.csv"
        aligned.to_csv(s_file, index=False)
        output_location = str(s_file)
        result_summary.update({
            "aligned_rows": len(aligned),
            "post_alignment_drift": post_check["has_drift"],
            "aligned_file": str(s_file),
            "message": f"Aligned {len(aligned)} rows to schema_contract.json v1.0.0 (has_drift={post_check['has_drift']}).",
        })

    elif op_key == "payment_reconciliation_flag":
        recon = reconcile_orders_and_payments(db)
        p_dir = recovery_root / "reconciliation"
        p_dir.mkdir(parents=True, exist_ok=True)
        p_file = p_dir / f"payment_exceptions_{ts_tag}.json"
        p_file.write_text(json.dumps(recon, indent=2), encoding="utf-8")
        output_location = str(p_file)
        result_summary.update({
            "flagged_missing": recon["missing_payment_count"],
            "flagged_failed": recon["failed_payment_count"],
            "flagged_mismatched": recon["mismatched_amount_count"],
            "flagged_duplicates": recon["duplicate_payment_extra_rows"],
            "variance_usd": recon["monetary_variance_usd"],
            "exception_file": str(p_file),
            "message": "Exported full payment reconciliation exception package for Finance review (source payments untouched).",
        })

    after_metrics = _snapshot_metrics(db, incident)
    if op_key == "schema_contract_alignment" and not result_summary.get("post_alignment_drift", True):
        after_metrics["failed_count"] = 0
        after_metrics["processing_status"] = "ALIGNED"

    exec_id = f"EXEC-{incident_id}-{uuid.uuid4().hex[:6].upper()}"
    execution = RecoveryExecution(
        execution_id=exec_id,
        incident_id=incident_id,
        action_id=action_id,
        approval_id=approval.approval_id if approval else None,
        operation_key=op_key,
        input_batch_id=incident.batch_id,
        output_location=output_location,
        executed_by=executed_by,
        before_metrics=before_metrics,
        after_metrics=after_metrics,
        result_summary=result_summary,
        status="COMPLETED",
    )
    db.add(execution)
    action.status = "EXECUTED"

    db.add(AuditLog(
        audit_id=f"AUD-{uuid.uuid4().hex[:8].upper()}",
        user_id=user_id,
        username=executed_by,
        incident_id=incident_id,
        action_id=action_id,
        event_type="RECOVERY_SIMULATION",
        decision="EXECUTED",
        input_batch=incident.batch_id,
        before_metrics=before_metrics,
        after_metrics=after_metrics,
        result=result_summary.get("message", "Completed simulation."),
    ))
    db.commit()
    db.refresh(execution)

    return {
        "execution_id": execution.execution_id,
        "incident_id": execution.incident_id,
        "action_id": execution.action_id,
        "operation_key": execution.operation_key,
        "output_location": execution.output_location,
        "before_metrics": before_metrics,
        "after_metrics": after_metrics,
        "result_summary": result_summary,
        "status": execution.status,
        "executed_by": execution.executed_by,
        "executed_at": execution.executed_at.isoformat() if execution.executed_at else None,
    }
