"""Recovery recommendation planner generating safe, ordered, allowlisted recovery plans."""
from __future__ import annotations

import uuid
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Incident, RecoveryAction, RecoveryPlan
from app.modules.srawan_observability.observability_engine import analyze_dependencies


PLAN_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "PARTIAL_LOAD": {
        "strategy": "Idempotent Partial Batch Replay (Staging Recovery Target)",
        "actions": [
            {
                "operation_key": "partial_batch_replay",
                "title": "Replay Missing Records from Verified Staging Source",
                "purpose": "Recover the missing 180 order rows from immutable staging source into a separate recovery output without duplicating the 320 already-loaded rows.",
                "preconditions": [
                    "Raw source CSV checksum matches batch registry.",
                    "Downstream stages (reconcile_payments, publish_dashboard) remain SKIPPED.",
                    "Human approval granted by Admin or Analyst.",
                ],
                "expected_outcome": "Recovered batch contains all 500/500 unique valid records (100% completeness).",
                "risk_level": "Medium",
                "requires_approval": True,
                "is_automated_check": False,
                "rollback_option": "Delete temporary recovery snapshot directory; raw CSV and staging remain untouched.",
            },
        ],
    },
    "DUPLICATE_BATCH": {
        "strategy": "Business-Key Staging Deduplication",
        "actions": [
            {
                "operation_key": "deduplicate_staging_batch",
                "title": "Deduplicate Staging Batch by order_id Business Key",
                "purpose": "Quarantine redundant duplicate order_id rows created by the retry replay while preserving the earliest authoritative record per order_id.",
                "preconditions": [
                    "Duplicate order_id keys confirmed by deterministic duplicate_detector.",
                    "Original raw orders_batch.csv remains immutable.",
                    "Human approval granted prior to execution.",
                ],
                "expected_outcome": "Zero duplicate order_id keys remain in active staging; revenue overstatement eliminated.",
                "risk_level": "Low",
                "requires_approval": True,
                "is_automated_check": False,
                "rollback_option": "Un-quarantine rows marked is_quarantined=True or restore from staging snapshot.",
            },
        ],
    },
    "PAYMENT_MISMATCH": {
        "strategy": "Reconciliation Exception Isolation & Finance Review Package",
        "actions": [
            {
                "operation_key": "payment_reconciliation_flag",
                "title": "Generate Auditable Payment Reconciliation Exception Pack",
                "purpose": "Write exact missing, failed, mismatched, and duplicate payment references to a separate recovery reconciliation artifact for finance settlement without altering monetary amounts.",
                "preconditions": [
                    "Order and payment totals computed deterministically in Python/SQL.",
                    "Human approval granted before exporting flagged exceptions.",
                ],
                "expected_outcome": "All discrepant order-payment references cataloged with exact USD variance for review.",
                "risk_level": "Low",
                "requires_approval": True,
                "is_automated_check": False,
                "rollback_option": "Archive generated exception report; zero source payment records modified.",
            },
        ],
    },
    "SCHEMA_DRIFT": {
        "strategy": "Schema Contract Compatibility Alignment",
        "actions": [
            {
                "operation_key": "schema_contract_alignment",
                "title": "Apply Non-Destructive Schema Alias & Type Alignment Copy",
                "purpose": "Map drifted columns (sku_id -> product_id), sanitize currency strings on unit_price, supply default 0.0 for missing discount, and write aligned file to recovery location.",
                "preconditions": [
                    "Schema drift report generated against schema_contract.json v1.0.0.",
                    "Raw drifted CSV preserved untouched for upstream team review.",
                    "Human approval granted.",
                ],
                "expected_outcome": "Aligned recovery CSV passes schema_contract.json v1.0.0 validation with 0 drift errors.",
                "risk_level": "Medium",
                "requires_approval": True,
                "is_automated_check": False,
                "rollback_option": "Discard aligned recovery CSV; original drifted file remains unchanged.",
            },
        ],
    },
    "LATE_ARRIVING_DATA": {
        "strategy": "Controlled Watermark Backfill (Incremental Partition)",
        "actions": [
            {
                "operation_key": "late_data_backfill",
                "title": "Backfill Late-Arriving Records into Recovery Partition",
                "purpose": "Process only records whose order_date precedes the last successful watermark without reloading full historical tables.",
                "preconditions": [
                    "Late records verified within configured 7-day backfill window.",
                    "Original raw files remain immutable.",
                    "Human approval granted.",
                ],
                "expected_outcome": "All late-arriving records safely written to isolated backfill partition with cleared late flag.",
                "risk_level": "Low",
                "requires_approval": True,
                "is_automated_check": False,
                "rollback_option": "Revert is_late flag and delete backfill partition artifact.",
            },
        ],
    },
    "DQ_THRESHOLD_BREACH": {
        "strategy": "Invalid Record Quarantine & Clean Batch Retention",
        "actions": [
            {
                "operation_key": "quarantine_invalid_records",
                "title": "Quarantine Invalid Order Records to Recovery Storage",
                "purpose": "Isolate records with negative quantities, invalid ISO dates, or missing customer/product foreign keys into data/recovery/quarantine so active staging meets quality SLA.",
                "preconditions": [
                    "Deterministic data-quality failure rate exceeds 3.0% threshold.",
                    "Raw input file remains unchanged.",
                    "Human approval granted prior to quarantine.",
                ],
                "expected_outcome": "Active staging batch failure rate drops to 0.0%; all invalid rows exported to quarantine CSV for root-cause fix.",
                "risk_level": "Low",
                "requires_approval": True,
                "is_automated_check": False,
                "rollback_option": "Restore quarantined rows by clearing is_quarantined flag in DB.",
            },
        ],
    },
}


def ensure_recovery_plan(db: Session, incident: Incident) -> Dict[str, Any]:
    """Retrieve or deterministically generate a safe, allowlisted recovery plan for an incident."""
    existing = db.query(RecoveryPlan).filter(RecoveryPlan.incident_id == incident.incident_id).first()
    if existing:
        return serialize_plan(existing)

    tmpl = PLAN_TEMPLATES.get(incident.category, PLAN_TEMPLATES["DQ_THRESHOLD_BREACH"])
    dep_info = analyze_dependencies(incident.pipeline_name, incident.affected_stage)
    plan_id = f"PLAN-{incident.incident_id}-{uuid.uuid4().hex[:6].upper()}"

    plan = RecoveryPlan(
        plan_id=plan_id,
        incident_id=incident.incident_id,
        strategy=tmpl["strategy"],
        dependency_info=dep_info,
        status="PENDING_APPROVAL",
    )
    db.add(plan)
    db.flush()

    for idx, act in enumerate(tmpl["actions"], start=1):
        op_key = act["operation_key"]
        if op_key not in settings.ALLOWED_RECOVERY_ACTIONS:
            raise ValueError(f"Operation '{op_key}' is not in ALLOWED_RECOVERY_ACTIONS allowlist.")
        db.add(RecoveryAction(
            action_id=f"ACT-{incident.incident_id}-{idx:02d}",
            plan_id=plan_id,
            incident_id=incident.incident_id,
            step_order=idx,
            operation_key=op_key,
            title=act["title"],
            purpose=act["purpose"],
            preconditions=act["preconditions"],
            expected_outcome=act["expected_outcome"],
            risk_level=act["risk_level"],
            requires_approval=act["requires_approval"],
            is_automated_check=act["is_automated_check"],
            rollback_option=act["rollback_option"],
            status="PENDING_APPROVAL",
        ))

    db.commit()
    db.refresh(plan)
    return serialize_plan(plan)


def serialize_plan(plan: RecoveryPlan) -> Dict[str, Any]:
    actions: List[dict] = []
    for a in sorted(plan.actions, key=lambda x: x.step_order):
        actions.append({
            "action_id": a.action_id,
            "plan_id": a.plan_id,
            "incident_id": a.incident_id,
            "step_order": a.step_order,
            "operation_key": a.operation_key,
            "title": a.title,
            "purpose": a.purpose,
            "preconditions": a.preconditions,
            "expected_outcome": a.expected_outcome,
            "risk_level": a.risk_level,
            "requires_approval": a.requires_approval,
            "is_automated_check": a.is_automated_check,
            "rollback_option": a.rollback_option,
            "status": a.status,
        })
    return {
        "plan_id": plan.plan_id,
        "incident_id": plan.incident_id,
        "strategy": plan.strategy,
        "dependency_info": plan.dependency_info,
        "status": plan.status,
        "actions": actions,
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
    }
