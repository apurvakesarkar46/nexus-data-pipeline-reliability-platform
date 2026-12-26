"""Post-recovery deterministic verification engine."""
from __future__ import annotations

import uuid
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.models import AuditLog, Incident, RecoveryExecution, VerificationResult
from app.modules.adarsh_qa_audit.effectiveness_scorecard import compute_scorecard


def run_verification(
    db: Session,
    execution_id: str,
    verified_by: str = "system",
) -> Dict[str, Any]:
    execution = db.query(RecoveryExecution).filter(RecoveryExecution.execution_id == execution_id).first()
    if not execution:
        raise ValueError(f"Execution '{execution_id}' not found.")

    incident = db.query(Incident).filter(Incident.incident_id == execution.incident_id).first()
    before = execution.before_metrics or {}
    after = execution.after_metrics or {}

    card = compute_scorecard(
        failed_before=int(before.get("failed_count", 0)),
        failed_after=int(after.get("failed_count", 0)),
        rejected_before=int(before.get("rejected_rows", 0)),
        rejected_after=int(after.get("rejected_rows", 0)),
        variance_before=float(before.get("reconciliation_variance_usd", 0.0)),
        variance_after=float(after.get("reconciliation_variance_usd", 0.0)),
        status_before=str(before.get("processing_status", "FAILED")),
        status_after=str(after.get("processing_status", "COMPLETED")),
        operation_key=execution.operation_key,
    )

    ver_id = f"VER-{execution.incident_id}-{uuid.uuid4().hex[:6].upper()}"
    vr = VerificationResult(
        verification_id=ver_id,
        execution_id=execution_id,
        incident_id=execution.incident_id,
        failed_count_before=card["failed_count_before"],
        failed_count_after=card["failed_count_after"],
        rejected_rows_before=card["rejected_rows_before"],
        rejected_rows_after=card["rejected_rows_after"],
        variance_before=card["variance_before"],
        variance_after=card["variance_after"],
        processing_status_before=card["processing_status_before"],
        processing_status_after=card["processing_status_after"],
        resolution_percentage=card["resolution_percentage"],
        verdict=card["verdict"],
        checks_detail=card["checks"],
    )
    db.add(vr)

    if incident:
        if card["verdict"] == "Resolved":
            incident.status = "RESOLVED"
        elif card["verdict"] == "Partially Resolved":
            incident.status = "PARTIALLY_RESOLVED"
        else:
            incident.status = "OPEN"

    db.add(AuditLog(
        audit_id=f"AUD-{uuid.uuid4().hex[:8].upper()}",
        username=verified_by,
        incident_id=execution.incident_id,
        action_id=execution.action_id,
        event_type="VERIFICATION",
        decision=card["verdict"].upper(),
        input_batch=execution.input_batch_id,
        before_metrics=before,
        after_metrics=after,
        result=f"Post-recovery verification verdict: {card['verdict']} ({card['resolution_percentage']}% resolved).",
    ))
    db.commit()
    db.refresh(vr)

    return {
        "verification_id": vr.verification_id,
        "execution_id": vr.execution_id,
        "incident_id": vr.incident_id,
        "scorecard": card,
        "verified_at": vr.verified_at.isoformat() if vr.verified_at else None,
    }
