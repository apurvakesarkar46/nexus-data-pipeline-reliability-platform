"""FastAPI routes for Member 2 (Srawan) - Incidents, Evidence, and Metrics."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Incident, IncidentEvidence, User
from app.modules.srawan_observability.duplicate_detector import detect_duplicate_orders
from app.modules.srawan_observability.incident_detector import run_all_detections, serialize_incident
from app.modules.srawan_observability.quality_engine import evaluate_order_quality
from app.modules.srawan_observability.reconciliation_engine import reconcile_orders_and_payments
from app.modules.srawan_observability.severity_engine import SEVERITY_RANK

router = APIRouter(prefix="/api/incidents", tags=["Observability & Incidents (Srawan)"])


@router.get("")
def list_incidents(
    severity: Optional[str] = None,
    category: Optional[str] = None,
    status_filter: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Incident)
    if severity:
        q = q.filter(Incident.severity == severity)
    if category:
        q = q.filter(Incident.category == category)
    if status_filter:
        q = q.filter(Incident.status == status_filter)
    incidents = q.all()
    if search:
        s = search.lower()
        incidents = [
            i for i in incidents
            if s in i.incident_id.lower()
            or s in i.title.lower()
            or s in i.pipeline_name.lower()
            or s in (i.summary or "").lower()
        ]
    incidents.sort(
        key=lambda i: (
            -i.priority_score,
            -SEVERITY_RANK.get(i.severity, 0),
            -abs(float((i.business_impact or {}).get("monetary_impact_usd", 0.0))),
            -i.affected_records,
            i.incident_id,
        )
    )
    return [serialize_incident(i) for i in incidents]


@router.get("/metrics/overview")
def get_incident_metrics_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return {
        "reconciliation": reconcile_orders_and_payments(db),
        "duplicates": detect_duplicate_orders(db),
        "data_quality": evaluate_order_quality(db),
    }


@router.post("/detect")
def trigger_incident_detection(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    detected = run_all_detections(db, triggered_by=current_user.username)
    return {
        "status": "COMPLETED",
        "rules_executed": 6,
        "incidents_detected": len(detected),
        "incidents": detected,
    }


@router.get("/{incident_id}")
def get_incident_detail(
    incident_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inc = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail=f"Incident '{incident_id}' not found.")
    return serialize_incident(inc, include_evidence=True)


@router.get("/{incident_id}/evidence")
def get_incident_evidence(
    incident_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inc = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail=f"Incident '{incident_id}' not found.")
    ev_items = db.query(IncidentEvidence).filter(IncidentEvidence.incident_id == incident_id).all()
    return {
        "incident_id": incident_id,
        "evidence_count": len(ev_items),
        "evidence": [
            {
                "evidence_ref": e.evidence_ref,
                "evidence_type": e.evidence_type,
                "source": e.source,
                "payload": e.payload,
                "collected_at": e.collected_at.isoformat() if e.collected_at else None,
            }
            for e in ev_items
        ],
    }
