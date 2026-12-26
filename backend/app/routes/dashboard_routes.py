"""Dashboard summary, metrics, and trend chart API routes."""
from __future__ import annotations

from collections import Counter
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import (
    Incident,
    OrderRecord,
    PipelineRun,
    RecoveryExecution,
    User,
    VerificationResult,
)
from app.modules.srawan_observability.duplicate_detector import detect_duplicate_orders
from app.modules.srawan_observability.quality_engine import evaluate_order_quality
from app.modules.srawan_observability.reconciliation_engine import reconcile_orders_and_payments
from app.modules.zaid_ai_recovery.ai_service import get_ai_status

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard & Analytics"])


@router.get("/summary")
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    runs = db.query(PipelineRun).all()
    incidents = db.query(Incident).all()
    verifications = db.query(VerificationResult).all()
    executions = db.query(RecoveryExecution).all()
    dup = detect_duplicate_orders(db)
    dq = evaluate_order_quality(db)
    recon = reconcile_orders_and_payments(db)

    active_incidents = [i for i in incidents if i.status not in ("RESOLVED",)]
    critical_incidents = [i for i in active_incidents if i.severity == "Critical"]
    resolved_ver = [v for v in verifications if v.verdict == "Resolved"]
    recovery_rate = (
        round((len(resolved_ver) / len(verifications)) * 100, 1)
        if verifications
        else 0.0
    )

    return {
        "total_runs": len(runs),
        "successful_runs": sum(1 for r in runs if r.status == "SUCCESS"),
        "failed_runs": sum(1 for r in runs if r.status == "FAILED"),
        "warning_runs": sum(1 for r in runs if r.status == "WARNING"),
        "total_incidents": len(incidents),
        "active_incidents": len(active_incidents),
        "critical_incidents": len(critical_incidents),
        "rows_processed": sum(r.processed_count for r in runs),
        "rows_loaded": sum(r.loaded_count for r in runs),
        "rows_rejected": sum(r.rejected_count for r in runs),
        "duplicate_records": dup["duplicate_extra_rows"],
        "invalid_order_records": dq["invalid_count"],
        "reconciliation_variance_usd": recon["monetary_variance_usd"],
        "recovery_executions": len(executions),
        "recovery_success_rate": recovery_rate,
        "quarantined_rows": db.query(OrderRecord).filter(OrderRecord.is_quarantined.is_(True)).count(),
        "ai_status": get_ai_status(),
    }


@router.get("/metrics")
def dashboard_metrics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    incidents = db.query(Incident).all()
    sev_counts = Counter(i.severity for i in incidents)
    cat_counts = Counter(i.category for i in incidents)
    status_counts = Counter(i.status for i in incidents)

    runs = db.query(PipelineRun).all()
    by_pipeline = {}
    for r in runs:
        entry = by_pipeline.setdefault(
            r.pipeline_name,
            {"pipeline": r.pipeline_name, "runs": 0, "success": 0, "failed": 0, "warning": 0, "avg_duration_s": 0.0, "total_dur": 0.0, "rows_loaded": 0},
        )
        entry["runs"] += 1
        entry["total_dur"] += r.duration_seconds
        entry["rows_loaded"] += r.loaded_count
        if r.status == "SUCCESS":
            entry["success"] += 1
        elif r.status == "FAILED":
            entry["failed"] += 1
        else:
            entry["warning"] += 1

    pipeline_perf = []
    for entry in by_pipeline.values():
        entry["avg_duration_s"] = round(entry["total_dur"] / max(1, entry["runs"]), 1)
        del entry["total_dur"]
        pipeline_perf.append(entry)

    dq = evaluate_order_quality(db)
    verifications = db.query(VerificationResult).all()
    ver_counts = Counter(v.verdict for v in verifications)

    return {
        "severity_distribution": [
            {"name": s, "value": sev_counts.get(s, 0)}
            for s in ("Critical", "High", "Medium", "Low")
        ],
        "category_distribution": [
            {"name": k, "value": v} for k, v in sorted(cat_counts.items())
        ],
        "status_distribution": [
            {"name": k, "value": v} for k, v in sorted(status_counts.items())
        ],
        "pipeline_performance": pipeline_perf,
        "dq_breakdown": [
            {"name": "Negative Qty", "count": dq["breakdown"]["negative_or_zero_quantity"]},
            {"name": "Invalid Date", "count": dq["breakdown"]["invalid_order_date"]},
            {"name": "Missing/Bad FK", "count": dq["breakdown"]["missing_or_invalid_fk"]},
        ],
        "recovery_effectiveness": [
            {"name": k, "value": ver_counts.get(k, 0)}
            for k in ("Resolved", "Partially Resolved", "Unresolved")
        ],
    }


@router.get("/trends")
def dashboard_trends(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    runs = db.query(PipelineRun).order_by(PipelineRun.start_time.asc()).all()
    execution_trends = [
        {
            "run_id": r.run_id.replace("RUN-", ""),
            "pipeline": r.pipeline_name,
            "date": r.start_time[:10],
            "source_count": r.source_count,
            "loaded_count": r.loaded_count,
            "rejected_count": r.rejected_count,
            "duration_seconds": round(r.duration_seconds, 1),
            "completeness_pct": round((r.loaded_count / max(1, r.source_count)) * 100, 1),
            "status": r.status,
        }
        for r in runs
    ]

    dq_trends = [
        {
            "run_id": r.run_id.replace("RUN-", ""),
            "date": r.start_time[:10],
            "quality_score": round(((r.source_count - r.rejected_count) / max(1, r.source_count)) * 100, 2),
            "rejected_pct": round((r.rejected_count / max(1, r.source_count)) * 100, 2),
        }
        for r in runs
    ]

    return {
        "execution_trends": execution_trends,
        "quality_trends": dq_trends,
    }
