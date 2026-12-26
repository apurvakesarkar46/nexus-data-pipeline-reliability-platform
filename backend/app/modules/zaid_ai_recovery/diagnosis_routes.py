"""FastAPI routes for Member 3 (Zaid) - AI Diagnosis & Status."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import AIDiagnosis, User
from app.modules.zaid_ai_recovery.ai_service import get_ai_status
from app.modules.zaid_ai_recovery.root_cause_analyzer import diagnose_incident

router = APIRouter(prefix="/api/ai", tags=["AI Diagnosis & Planner (Zaid)"])


@router.get("/status")
def ai_provider_status(current_user: User = Depends(get_current_user)):
    return get_ai_status()


@router.post("/diagnose/{incident_id}")
def diagnose(
    incident_id: str,
    force_fallback: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return diagnose_incident(db, incident_id, requested_by=current_user.username, force_fallback=force_fallback)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/diagnoses/{incident_id}")
def list_diagnoses_for_incident(
    incident_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(AIDiagnosis)
        .filter(AIDiagnosis.incident_id == incident_id)
        .order_by(AIDiagnosis.created_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "incident_id": r.incident_id,
            "mode": r.mode,
            "provider": r.provider,
            "model_name": r.model_name,
            "summary": r.summary,
            "likely_cause": r.likely_cause,
            "evidence_refs": r.evidence_refs,
            "diagnostic_checks": r.diagnostic_checks,
            "recommended_actions": r.recommended_actions,
            "risks": r.risks,
            "expected_outcomes": r.expected_outcomes,
            "approval_requirements": r.approval_requirements,
            "confidence": r.confidence,
            "raw_validated": r.raw_validated,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]
