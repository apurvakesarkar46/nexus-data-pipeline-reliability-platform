"""Root-cause analyzer assembling scoped deterministic context and persisting AI diagnosis."""
from __future__ import annotations

import uuid
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.models import AIDiagnosis, AuditLog, Incident, IncidentEvidence
from app.modules.zaid_ai_recovery.ai_service import run_ai_diagnosis
from app.modules.zaid_ai_recovery.recovery_planner import ensure_recovery_plan


def diagnose_incident(
    db: Session,
    incident_id: str,
    requested_by: str = "system",
    force_fallback: bool = False,
) -> Dict[str, Any]:
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not incident:
        raise ValueError(f"Incident '{incident_id}' not found.")

    evidence_rows = db.query(IncidentEvidence).filter(IncidentEvidence.incident_id == incident_id).all()
    evidence_refs = [e.evidence_ref for e in evidence_rows]

    # Build strictly scoped context (never dump full raw DB)
    compact_evidence = []
    for e in evidence_rows:
        payload = e.payload
        if isinstance(payload, dict):
            # Trim large sample lists to keep context clean and focused
            trimmed = {
                k: (v[:5] if isinstance(v, list) and len(v) > 5 else v)
                for k, v in payload.items()
            }
        elif isinstance(payload, list):
            trimmed = payload[:5]
        else:
            trimmed = payload
        compact_evidence.append({
            "evidence_ref": e.evidence_ref,
            "evidence_type": e.evidence_type,
            "source": e.source,
            "summary_payload": trimmed,
        })

    context = {
        "incident_id": incident.incident_id,
        "pipeline_name": incident.pipeline_name,
        "category": incident.category,
        "severity": incident.severity,
        "detection_rule": incident.detection_rule,
        "affected_stage": incident.affected_stage,
        "affected_records": incident.affected_records,
        "business_impact": incident.business_impact,
        "summary": incident.summary,
        "evidence_refs": evidence_refs,
        "evidence_details": compact_evidence,
    }

    ai_result = run_ai_diagnosis(context, force_fallback=force_fallback)
    diag = ai_result["diagnosis"]

    record = AIDiagnosis(
        incident_id=incident_id,
        mode=ai_result["mode"],
        provider=ai_result["provider"],
        model_name=ai_result["model_name"],
        summary=diag["summary"],
        likely_cause=diag["likely_cause"],
        evidence_refs=diag["evidence_refs"],
        diagnostic_checks=diag.get("diagnostic_checks", []),
        recommended_actions=diag["recommended_actions"],
        risks=diag["risks"],
        expected_outcomes=diag.get("expected_outcomes", []),
        approval_requirements=diag.get("approval_requirements", ["Explicit human approval required."]),
        confidence=diag["confidence"],
        raw_validated=ai_result["raw_validated"],
    )
    db.add(record)

    if incident.status == "OPEN":
        incident.status = "DIAGNOSED"

    # Also ensure recovery plan exists
    plan = ensure_recovery_plan(db, incident)

    db.add(AuditLog(
        audit_id=f"AUD-{uuid.uuid4().hex[:8].upper()}",
        username=requested_by,
        incident_id=incident_id,
        event_type="AI_DIAGNOSIS",
        decision=ai_result["mode"].upper(),
        result=f"Generated {ai_result['mode']} diagnosis (confidence={diag['confidence']}).",
    ))
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "incident_id": record.incident_id,
        "mode": record.mode,
        "provider": record.provider,
        "model_name": record.model_name,
        "fallback_reason": ai_result.get("fallback_reason"),
        "summary": record.summary,
        "likely_cause": record.likely_cause,
        "evidence_refs": record.evidence_refs,
        "diagnostic_checks": record.diagnostic_checks,
        "recommended_actions": record.recommended_actions,
        "risks": record.risks,
        "expected_outcomes": record.expected_outcomes,
        "approval_requirements": record.approval_requirements,
        "confidence": record.confidence,
        "raw_validated": record.raw_validated,
        "recovery_plan": plan,
        "created_at": record.created_at.isoformat() if record.created_at else None,
    }
