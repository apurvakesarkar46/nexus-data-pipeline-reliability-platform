"""Recovery plans, human approval/rejection gate, simulation, and history routes."""
from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import ApprovalRecord, Incident, RecoveryAction, RecoveryExecution, RecoveryPlan, User
from app.modules.adarsh_qa_audit.audit_logger import record_audit_event
from app.modules.anmol_recovery_engine.recovery_simulator import execute_approved_recovery
from app.modules.anmol_recovery_engine.verification_engine import run_verification
from app.modules.zaid_ai_recovery.recovery_planner import ensure_recovery_plan
from app.schemas import ApprovalRequest, SimulateRecoveryRequest

router = APIRouter(prefix="/api/recovery", tags=["Recovery & Human Approval Gate"])


@router.get("/plans/{incident_id}")
def get_recovery_plan(
    incident_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail=f"Incident '{incident_id}' not found.")
    plan = ensure_recovery_plan(db, incident)
    approvals = (
        db.query(ApprovalRecord)
        .filter(ApprovalRecord.incident_id == incident_id)
        .order_by(ApprovalRecord.decided_at.desc())
        .all()
    )
    plan["approvals"] = [
        {
            "approval_id": a.approval_id,
            "action_id": a.action_id,
            "username": a.username,
            "decision": a.decision,
            "reason": a.reason,
            "preconditions_checked": a.preconditions_checked,
            "decided_at": a.decided_at.isoformat() if a.decided_at else None,
        }
        for a in approvals
    ]
    return plan


@router.post("/approve")
def approve_recovery_action(
    payload: ApprovalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    action = db.query(RecoveryAction).filter(
        RecoveryAction.action_id == payload.action_id,
        RecoveryAction.incident_id == payload.incident_id,
    ).first()
    if not action:
        raise HTTPException(status_code=404, detail="Recovery action not found.")
    if not payload.preconditions_checked:
        raise HTTPException(status_code=400, detail="Preconditions must be verified before approval.")

    approval_id = f"APP-{uuid.uuid4().hex[:8].upper()}"
    rec = ApprovalRecord(
        approval_id=approval_id,
        incident_id=payload.incident_id,
        action_id=payload.action_id,
        user_id=current_user.id,
        username=current_user.username,
        decision="APPROVED",
        reason=payload.reason,
        preconditions_checked=payload.preconditions_checked,
    )
    db.add(rec)
    action.status = "APPROVED"
    plan = db.query(RecoveryPlan).filter(RecoveryPlan.plan_id == action.plan_id).first()
    if plan:
        plan.status = "APPROVED"
    inc = db.query(Incident).filter(Incident.incident_id == payload.incident_id).first()
    if inc and inc.status in ("OPEN", "DIAGNOSED", "PLAN_READY"):
        inc.status = "APPROVED"
    db.commit()

    record_audit_event(
        db, user_id=current_user.id, username=current_user.username,
        incident_id=payload.incident_id, action_id=payload.action_id,
        event_type="APPROVAL", decision="APPROVED",
        input_batch=inc.batch_id if inc else None,
        result=f"Approved action {payload.action_id}: {payload.reason}",
    )
    return {
        "approval_id": approval_id,
        "incident_id": payload.incident_id,
        "action_id": payload.action_id,
        "decision": "APPROVED",
        "approved_by": current_user.username,
        "reason": payload.reason,
    }


@router.post("/reject")
def reject_recovery_action(
    payload: ApprovalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    action = db.query(RecoveryAction).filter(
        RecoveryAction.action_id == payload.action_id,
        RecoveryAction.incident_id == payload.incident_id,
    ).first()
    if not action:
        raise HTTPException(status_code=404, detail="Recovery action not found.")

    approval_id = f"REJ-{uuid.uuid4().hex[:8].upper()}"
    rec = ApprovalRecord(
        approval_id=approval_id,
        incident_id=payload.incident_id,
        action_id=payload.action_id,
        user_id=current_user.id,
        username=current_user.username,
        decision="REJECTED",
        reason=payload.reason,
        preconditions_checked=payload.preconditions_checked,
    )
    db.add(rec)
    action.status = "REJECTED"
    inc = db.query(Incident).filter(Incident.incident_id == payload.incident_id).first()
    db.commit()

    record_audit_event(
        db, user_id=current_user.id, username=current_user.username,
        incident_id=payload.incident_id, action_id=payload.action_id,
        event_type="REJECTION", decision="REJECTED",
        input_batch=inc.batch_id if inc else None,
        result=f"Rejected action {payload.action_id}: {payload.reason}",
    )
    return {
        "approval_id": approval_id,
        "incident_id": payload.incident_id,
        "action_id": payload.action_id,
        "decision": "REJECTED",
        "rejected_by": current_user.username,
        "reason": payload.reason,
    }


@router.post("/simulate")
def simulate_recovery(
    payload: SimulateRecoveryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        exec_result = execute_approved_recovery(
            db,
            incident_id=payload.incident_id,
            action_id=payload.action_id,
            executed_by=current_user.username,
            user_id=current_user.id,
        )
        # Automatically trigger post-recovery deterministic verification
        ver = run_verification(db, exec_result["execution_id"], verified_by=current_user.username)
        exec_result["verification"] = ver
        return exec_result
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/history")
def recovery_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = db.query(RecoveryExecution).order_by(RecoveryExecution.executed_at.desc()).all()
    items = []
    for r in rows:
        ver = r.verifications[-1] if r.verifications else None
        items.append({
            "execution_id": r.execution_id,
            "incident_id": r.incident_id,
            "action_id": r.action_id,
            "approval_id": r.approval_id,
            "operation_key": r.operation_key,
            "input_batch_id": r.input_batch_id,
            "output_location": r.output_location,
            "executed_by": r.executed_by,
            "before_metrics": r.before_metrics,
            "after_metrics": r.after_metrics,
            "result_summary": r.result_summary,
            "status": r.status,
            "executed_at": r.executed_at.isoformat() if r.executed_at else None,
            "verification": {
                "verification_id": ver.verification_id,
                "verdict": ver.verdict,
                "resolution_percentage": ver.resolution_percentage,
                "failed_count_before": ver.failed_count_before,
                "failed_count_after": ver.failed_count_after,
            } if ver else None,
        })
    return items
