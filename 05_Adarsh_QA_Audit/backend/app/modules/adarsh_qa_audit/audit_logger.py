"""Audit trail logger recording user, incident, action, decision, metrics, and result."""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models import AuditLog


def record_audit_event(
    db: Session,
    *,
    username: str,
    event_type: str,
    decision: Optional[str] = None,
    user_id: Optional[int] = None,
    incident_id: Optional[str] = None,
    action_id: Optional[str] = None,
    input_batch: Optional[str] = None,
    before_metrics: Optional[Dict[str, Any]] = None,
    after_metrics: Optional[Dict[str, Any]] = None,
    result: str = "",
) -> AuditLog:
    entry = AuditLog(
        audit_id=f"AUD-{uuid.uuid4().hex[:8].upper()}",
        user_id=user_id,
        username=username,
        incident_id=incident_id,
        action_id=action_id,
        event_type=event_type,
        decision=decision,
        input_batch=input_batch,
        before_metrics=before_metrics,
        after_metrics=after_metrics,
        result=result,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def fetch_audit_logs(db: Session, incident_id: Optional[str] = None, limit: int = 200) -> List[Dict[str, Any]]:
    q = db.query(AuditLog)
    if incident_id:
        q = q.filter(AuditLog.incident_id == incident_id)
    rows = q.order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "audit_id": r.audit_id,
            "user_id": r.user_id,
            "username": r.username,
            "incident_id": r.incident_id,
            "action_id": r.action_id,
            "event_type": r.event_type,
            "decision": r.decision,
            "input_batch": r.input_batch,
            "before_metrics": r.before_metrics,
            "after_metrics": r.after_metrics,
            "result": r.result,
            "timestamp": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]
