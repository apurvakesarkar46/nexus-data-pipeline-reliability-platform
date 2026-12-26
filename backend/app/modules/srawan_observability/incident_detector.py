"""Deterministic incident detection engine covering all 6 mandatory rules (INC-01 .. INC-06)."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    AuditLog,
    Incident,
    IncidentEvidence,
    OrderRecord,
    PipelineLog,
    PipelineRun,
)
from app.modules.apurva_data_engineering.ingestion_engine import load_input_file
from app.modules.apurva_data_engineering.schema_validator import detect_schema_drift
from app.modules.srawan_observability.duplicate_detector import detect_duplicate_orders
from app.modules.srawan_observability.observability_engine import analyze_dependencies, load_pipeline_config
from app.modules.srawan_observability.quality_engine import evaluate_order_quality
from app.modules.srawan_observability.reconciliation_engine import reconcile_orders_and_payments
from app.modules.srawan_observability.severity_engine import calculate_priority_score, classify_severity


def _upsert_incident(db: Session, spec: Dict[str, Any], evidence_list: List[Dict[str, Any]]) -> Incident:
    inc_id = spec["incident_id"]
    existing = db.query(Incident).filter(Incident.incident_id == inc_id).first()
    if existing:
        existing.severity = spec["severity"]
        existing.priority_score = spec["priority_score"]
        existing.priority_breakdown = spec["priority_breakdown"]
        existing.affected_records = spec["affected_records"]
        existing.business_impact = spec["business_impact"]
        existing.summary = spec["summary"]
        # Preserve RESOLVED / PARTIALLY_RESOLVED if already recovered
        if existing.status not in ("RESOLVED", "PARTIALLY_RESOLVED"):
            existing.status = spec.get("status", existing.status)
        existing.updated_at = datetime.now(timezone.utc)
        db.query(IncidentEvidence).filter(IncidentEvidence.incident_id == inc_id).delete()
        incident = existing
    else:
        incident = Incident(
            incident_id=inc_id,
            run_id=spec.get("run_id"),
            batch_id=spec.get("batch_id"),
            pipeline_name=spec["pipeline_name"],
            category=spec["category"],
            title=spec["title"],
            severity=spec["severity"],
            priority_score=spec["priority_score"],
            priority_breakdown=spec["priority_breakdown"],
            detection_rule=spec["detection_rule"],
            affected_stage=spec["affected_stage"],
            affected_records=spec["affected_records"],
            business_impact=spec["business_impact"],
            summary=spec["summary"],
            status=spec.get("status", "OPEN"),
        )
        db.add(incident)
        db.flush()

    for ev in evidence_list:
        db.add(IncidentEvidence(
            incident_id=inc_id,
            evidence_ref=ev["evidence_ref"],
            evidence_type=ev["evidence_type"],
            source=ev["source"],
            payload=ev["payload"],
        ))
    db.commit()
    db.refresh(incident)
    return incident


def run_all_detections(db: Session, triggered_by: str = "system") -> List[Dict[str, Any]]:
    """Run all 6 deterministic rules (INC-01..INC-06), calculate impact in Python/SQL, and persist incidents."""
    cfg = load_pipeline_config()
    thresholds = cfg["thresholds"]
    watermark_ts = cfg["watermark"]["orders_last_successful_ts"]

    # Determine average order value strictly from valid clean DB orders
    valid_orders = db.query(OrderRecord).filter(
        OrderRecord.is_valid.is_(True), OrderRecord.is_quarantined.is_(False)
    ).all()
    avg_order_value = (
        round(sum(float(o.total_amount or 0.0) for o in valid_orders) / len(valid_orders), 2)
        if valid_orders
        else 150.00
    )

    latest_order_batch = valid_orders[0].batch_id if valid_orders else None
    detected_incidents: List[Incident] = []

    # ---------------------------------------------------------
    # INC-01: Partial pipeline load
    # ---------------------------------------------------------
    partial_run = db.query(PipelineRun).filter(PipelineRun.run_id == "RUN-INC01-PARTIAL").first()
    if not partial_run:
        # fallback: find any run where loaded < source * min_ratio
        for r in db.query(PipelineRun).all():
            if r.source_count > 0 and r.loaded_count > 0 and (r.loaded_count / r.source_count) < thresholds["partial_load_min_ratio"]:
                partial_run = r
                break

    if partial_run and partial_run.loaded_count < partial_run.source_count:
        missing_rows = max(0, partial_run.source_count - partial_run.loaded_count)
        est_impact_usd = round(missing_rows * avg_order_value, 2)
        dep_info = analyze_dependencies(partial_run.pipeline_name, partial_run.failure_stage or "load_target")
        logs = db.query(PipelineLog).filter(PipelineLog.run_id == partial_run.run_id).all()
        sev = classify_severity(
            category="PARTIAL_LOAD", affected_records=missing_rows,
            monetary_impact_usd=est_impact_usd, pipeline_failed=(partial_run.status == "FAILED"),
        )
        score, breakdown = calculate_priority_score(
            severity=sev, affected_records=missing_rows,
            monetary_impact_usd=est_impact_usd, pipeline_criticality=partial_run.criticality,
        )
        inc = _upsert_incident(
            db,
            {
                "incident_id": "INC-01",
                "run_id": partial_run.run_id,
                "batch_id": latest_order_batch,
                "pipeline_name": partial_run.pipeline_name,
                "category": "PARTIAL_LOAD",
                "title": "Partial Pipeline Load Detected",
                "severity": sev,
                "priority_score": score,
                "priority_breakdown": breakdown,
                "detection_rule": "RULE_INC01_PARTIAL_LOAD_RATIO_LT_0_90",
                "affected_stage": partial_run.failure_stage or "load_target",
                "affected_records": missing_rows,
                "business_impact": {
                    "missing_order_count": missing_rows,
                    "loaded_order_count": partial_run.loaded_count,
                    "source_order_count": partial_run.source_count,
                    "load_completeness_pct": round((partial_run.loaded_count / max(1, partial_run.source_count)) * 100, 2),
                    "estimated_revenue_at_risk_usd": est_impact_usd,
                    "dashboard_metrics_at_risk": ["Daily Revenue", "Total Orders", "Conversion Rate"],
                    "monetary_impact_usd": est_impact_usd,
                },
                "summary": f"Run {partial_run.run_id} read {partial_run.source_count} rows but loaded only {partial_run.loaded_count} ({missing_rows} missing).",
            },
            [
                {
                    "evidence_ref": "EV-INC01-METRIC-1",
                    "evidence_type": "metric",
                    "source": "pipeline_runs",
                    "payload": {
                        "run_id": partial_run.run_id,
                        "source_count": partial_run.source_count,
                        "loaded_count": partial_run.loaded_count,
                        "missing_count": missing_rows,
                        "status": partial_run.status,
                    },
                },
                {
                    "evidence_ref": "EV-INC01-DAG-1",
                    "evidence_type": "dependency",
                    "source": "pipeline_config.json",
                    "payload": dep_info,
                },
                {
                    "evidence_ref": "EV-INC01-LOG-1",
                    "evidence_type": "log",
                    "source": "pipeline_logs",
                    "payload": [{"timestamp": l.timestamp, "severity": l.severity, "error_code": l.error_code, "message": l.message} for l in logs],
                },
            ],
        )
        detected_incidents.append(inc)

    # ---------------------------------------------------------
    # INC-02: Duplicate batch after retry
    # ---------------------------------------------------------
    dup_report = detect_duplicate_orders(db)
    dup_run = db.query(PipelineRun).filter(PipelineRun.run_id == "RUN-INC02-DUPLICATE").first()
    if dup_report["duplicate_extra_rows"] > 0 or dup_run:
        dup_rows = dup_report["duplicate_extra_rows"]
        dup_val = dup_report["duplicate_revenue_overstatement_usd"]
        sev = classify_severity(
            category="DUPLICATE_BATCH", affected_records=dup_rows, monetary_impact_usd=dup_val,
        )
        score, breakdown = calculate_priority_score(
            severity=sev, affected_records=dup_rows, monetary_impact_usd=dup_val, pipeline_criticality=5.0,
        )
        logs = db.query(PipelineLog).filter(PipelineLog.run_id == "RUN-INC02-DUPLICATE").all()
        inc = _upsert_incident(
            db,
            {
                "incident_id": "INC-02",
                "run_id": dup_run.run_id if dup_run else None,
                "batch_id": latest_order_batch,
                "pipeline_name": dup_run.pipeline_name if dup_run else "orders_etl_daily",
                "category": "DUPLICATE_BATCH",
                "title": "Duplicate Batch After Retry",
                "severity": sev,
                "priority_score": score,
                "priority_breakdown": breakdown,
                "detection_rule": "RULE_INC02_DUPLICATE_BUSINESS_KEY_ORDER_ID",
                "affected_stage": "load_target",
                "affected_records": dup_rows,
                "business_impact": {
                    "duplicate_order_count": dup_rows,
                    "duplicate_unique_keys": dup_report["duplicate_key_count"],
                    "duplicate_revenue_overstatement_usd": dup_val,
                    "dashboard_metrics_at_risk": ["Order Volume", "Gross Revenue", "AOV"],
                    "monetary_impact_usd": dup_val,
                },
                "summary": f"Detected {dup_rows} duplicate order rows across {dup_report['duplicate_key_count']} order_id keys after retry.",
            },
            [
                {
                    "evidence_ref": "EV-INC02-DUP-1",
                    "evidence_type": "duplicate",
                    "source": "orders",
                    "payload": dup_report,
                },
                {
                    "evidence_ref": "EV-INC02-LOG-1",
                    "evidence_type": "log",
                    "source": "pipeline_logs",
                    "payload": [{"timestamp": l.timestamp, "severity": l.severity, "error_code": l.error_code, "message": l.message} for l in logs],
                },
            ],
        )
        detected_incidents.append(inc)

    # ---------------------------------------------------------
    # INC-03: Payment reconciliation mismatch
    # ---------------------------------------------------------
    recon = reconcile_orders_and_payments(db, tolerance_usd=thresholds["payment_variance_tolerance_usd"])
    recon_run = db.query(PipelineRun).filter(PipelineRun.run_id == "RUN-INC03-RECON").first()
    total_recon_issues = (
        recon["missing_payment_count"]
        + recon["failed_payment_count"]
        + recon["mismatched_amount_count"]
        + recon["duplicate_payment_extra_rows"]
    )
    if not recon["is_reconciled"] or recon_run:
        sev = classify_severity(
            category="PAYMENT_MISMATCH",
            affected_records=total_recon_issues,
            monetary_impact_usd=recon["monetary_variance_usd"],
        )
        score, breakdown = calculate_priority_score(
            severity=sev,
            affected_records=total_recon_issues,
            monetary_impact_usd=recon["monetary_variance_usd"],
            pipeline_criticality=5.0,
        )
        logs = db.query(PipelineLog).filter(PipelineLog.run_id == "RUN-INC03-RECON").all()
        inc = _upsert_incident(
            db,
            {
                "incident_id": "INC-03",
                "run_id": recon_run.run_id if recon_run else None,
                "batch_id": latest_order_batch,
                "pipeline_name": recon_run.pipeline_name if recon_run else "payments_reconciliation_daily",
                "category": "PAYMENT_MISMATCH",
                "title": "Payment Reconciliation Mismatch",
                "severity": sev,
                "priority_score": score,
                "priority_breakdown": breakdown,
                "detection_rule": "RULE_INC03_PAYMENT_VARIANCE_EXCEEDS_TOLERANCE",
                "affected_stage": "match_orders",
                "affected_records": total_recon_issues,
                "business_impact": {
                    "missing_payment_count": recon["missing_payment_count"],
                    "failed_payment_count": recon["failed_payment_count"],
                    "mismatched_amount_count": recon["mismatched_amount_count"],
                    "duplicate_payment_count": recon["duplicate_payment_extra_rows"],
                    "expected_total_usd": recon["expected_total_usd"],
                    "collected_unique_total_usd": recon["collected_unique_total_usd"],
                    "payment_amount_difference_usd": recon["monetary_variance_usd"],
                    "duplicate_overbill_usd": recon["duplicate_overbill_usd"],
                    "dashboard_metrics_at_risk": ["Net Revenue", "Cash Settlement", "Finance Close Report"],
                    "monetary_impact_usd": abs(recon["monetary_variance_usd"]),
                },
                "summary": (
                    f"Reconciliation variance of ${recon['monetary_variance_usd']:,.2f}: "
                    f"{recon['missing_payment_count']} missing, {recon['failed_payment_count']} failed, "
                    f"{recon['mismatched_amount_count']} mismatched, {recon['duplicate_payment_extra_rows']} duplicate payments."
                ),
            },
            [
                {
                    "evidence_ref": "EV-INC03-RECON-1",
                    "evidence_type": "reconciliation",
                    "source": "orders + payments",
                    "payload": recon,
                },
                {
                    "evidence_ref": "EV-INC03-LOG-1",
                    "evidence_type": "log",
                    "source": "pipeline_logs",
                    "payload": [{"timestamp": l.timestamp, "severity": l.severity, "error_code": l.error_code, "message": l.message} for l in logs],
                },
            ],
        )
        detected_incidents.append(inc)

    # ---------------------------------------------------------
    # INC-04: Schema drift
    # ---------------------------------------------------------
    drift_file = settings.DATA_RAW_DIR / "scenarios" / "inc04_orders_schema_drift.csv"
    drift_run = db.query(PipelineRun).filter(PipelineRun.run_id == "RUN-INC04-SCHEMA").first()
    if drift_file.exists():
        drift_df = load_input_file(drift_file)
        drift_report = detect_schema_drift(drift_df, "orders")
        if drift_report["has_drift"]:
            affected_rows = drift_run.source_count if drift_run else len(drift_df)
            est_impact = round(affected_rows * avg_order_value * 0.5, 2)
            sev = classify_severity(
                category="SCHEMA_DRIFT", affected_records=affected_rows,
                monetary_impact_usd=est_impact, pipeline_failed=True,
            )
            score, breakdown = calculate_priority_score(
                severity=sev, affected_records=affected_rows,
                monetary_impact_usd=est_impact, pipeline_criticality=drift_run.criticality if drift_run else 4.0,
            )
            logs = db.query(PipelineLog).filter(PipelineLog.run_id == "RUN-INC04-SCHEMA").all()
            inc = _upsert_incident(
                db,
                {
                    "incident_id": "INC-04",
                    "run_id": drift_run.run_id if drift_run else None,
                    "batch_id": "SCENARIO-INC04-DRIFT",
                    "pipeline_name": drift_run.pipeline_name if drift_run else "inventory_snapshot_hourly",
                    "category": "SCHEMA_DRIFT",
                    "title": "Upstream Schema Contract Drift",
                    "severity": sev,
                    "priority_score": score,
                    "priority_breakdown": breakdown,
                    "detection_rule": "RULE_INC04_SCHEMA_CONTRACT_MISMATCH",
                    "affected_stage": "schema_validate",
                    "affected_records": affected_rows,
                    "business_impact": {
                        "drift_count": drift_report["drift_count"],
                        "added_columns": drift_report["added_columns"],
                        "removed_columns": drift_report["removed_columns"],
                        "renamed_columns": drift_report["renamed_columns"],
                        "type_changed_columns": [c["column"] for c in drift_report["type_changed_columns"]],
                        "blocked_rows": affected_rows,
                        "dashboard_metrics_at_risk": ["Product Revenue", "SKU Analytics", "Inventory Sync"],
                        "monetary_impact_usd": est_impact,
                    },
                    "summary": (
                        f"Schema drift detected: {len(drift_report['renamed_columns'])} renamed, "
                        f"{len(drift_report['removed_columns'])} removed, {len(drift_report['added_columns'])} added, "
                        f"{len(drift_report['type_changed_columns'])} type-changed column(s)."
                    ),
                },
                [
                    {
                        "evidence_ref": "EV-INC04-SCHEMA-1",
                        "evidence_type": "schema_diff",
                        "source": drift_file.name,
                        "payload": drift_report,
                    },
                    {
                        "evidence_ref": "EV-INC04-LOG-1",
                        "evidence_type": "log",
                        "source": "pipeline_logs",
                        "payload": [{"timestamp": l.timestamp, "severity": l.severity, "error_code": l.error_code, "message": l.message} for l in logs],
                    },
                ],
            )
            detected_incidents.append(inc)

    # ---------------------------------------------------------
    # INC-05: Late-arriving data
    # ---------------------------------------------------------
    late_orders = db.query(OrderRecord).filter(
        OrderRecord.is_late.is_(True), OrderRecord.is_quarantined.is_(False)
    ).all()
    late_run = db.query(PipelineRun).filter(PipelineRun.run_id == "RUN-INC05-LATE").first()
    if late_orders or late_run:
        late_val = round(sum(float(o.total_amount or 0.0) for o in late_orders), 2)
        sev = classify_severity(
            category="LATE_ARRIVING_DATA", affected_records=len(late_orders), monetary_impact_usd=late_val,
        )
        score, breakdown = calculate_priority_score(
            severity=sev, affected_records=len(late_orders), monetary_impact_usd=late_val, pipeline_criticality=3.0,
        )
        logs = db.query(PipelineLog).filter(PipelineLog.run_id == "RUN-INC05-LATE").all()
        inc = _upsert_incident(
            db,
            {
                "incident_id": "INC-05",
                "run_id": late_run.run_id if late_run else None,
                "batch_id": latest_order_batch,
                "pipeline_name": late_run.pipeline_name if late_run else "delivery_events_stream",
                "category": "LATE_ARRIVING_DATA",
                "title": "Late-Arriving Data Before Watermark",
                "severity": sev,
                "priority_score": score,
                "priority_breakdown": breakdown,
                "detection_rule": "RULE_INC05_EVENT_DATE_BEFORE_WATERMARK",
                "affected_stage": "watermark_check",
                "affected_records": len(late_orders),
                "business_impact": {
                    "delayed_records": len(late_orders),
                    "watermark_ts": watermark_ts,
                    "delayed_revenue_usd": late_val,
                    "affected_products": sorted({o.product_id for o in late_orders if o.product_id})[:15],
                    "dashboard_metrics_at_risk": ["Historical Daily Revenue", "SLA Delivery Lag", "Cohort Retention"],
                    "monetary_impact_usd": late_val,
                },
                "summary": f"{len(late_orders)} order records arrived with event dates earlier than watermark {watermark_ts}.",
            },
            [
                {
                    "evidence_ref": "EV-INC05-WM-1",
                    "evidence_type": "watermark",
                    "source": "orders",
                    "payload": {
                        "last_successful_watermark": watermark_ts,
                        "late_record_count": len(late_orders),
                        "sample_records": [
                            {"order_id": o.order_id, "order_date": o.order_date, "product_id": o.product_id, "total_amount": round(o.total_amount, 2)}
                            for o in late_orders[:15]
                        ],
                    },
                },
                {
                    "evidence_ref": "EV-INC05-LOG-1",
                    "evidence_type": "log",
                    "source": "pipeline_logs",
                    "payload": [{"timestamp": l.timestamp, "severity": l.severity, "error_code": l.error_code, "message": l.message} for l in logs],
                },
            ],
        )
        detected_incidents.append(inc)

    # ---------------------------------------------------------
    # INC-06: Data-quality threshold breach
    # ---------------------------------------------------------
    dq_report = evaluate_order_quality(db, max_failure_rate=thresholds["max_dq_failure_rate"])
    dq_run = db.query(PipelineRun).filter(PipelineRun.run_id == "RUN-INC06-QUALITY").first()
    if dq_report["threshold_breached"] or dq_run:
        bad_count = dq_report["invalid_count"]
        est_impact = round(bad_count * avg_order_value, 2)
        sev = classify_severity(
            category="DQ_THRESHOLD_BREACH",
            affected_records=bad_count,
            monetary_impact_usd=est_impact,
            failure_rate_pct=dq_report["failure_percentage"],
        )
        score, breakdown = calculate_priority_score(
            severity=sev,
            affected_records=bad_count,
            monetary_impact_usd=est_impact,
            pipeline_criticality=5.0,
        )
        logs = db.query(PipelineLog).filter(PipelineLog.run_id == "RUN-INC06-QUALITY").all()
        inc = _upsert_incident(
            db,
            {
                "incident_id": "INC-06",
                "run_id": dq_run.run_id if dq_run else None,
                "batch_id": latest_order_batch,
                "pipeline_name": dq_run.pipeline_name if dq_run else "orders_etl_daily",
                "category": "DQ_THRESHOLD_BREACH",
                "title": "Data-Quality Threshold Breach",
                "severity": sev,
                "priority_score": score,
                "priority_breakdown": breakdown,
                "detection_rule": "RULE_INC06_DQ_FAILURE_RATE_GT_THRESHOLD",
                "affected_stage": "dq_check",
                "affected_records": bad_count,
                "business_impact": {
                    "invalid_records": bad_count,
                    "failure_percentage": dq_report["failure_percentage"],
                    "threshold_percentage": dq_report["threshold_percentage"],
                    "breakdown": dq_report["breakdown"],
                    "affected_products": dq_report["affected_products"],
                    "recommended_decision": dq_report["recommended_action"],
                    "dashboard_metrics_at_risk": ["Units Sold", "Inventory Turnover", "Customer Segmentation"],
                    "monetary_impact_usd": est_impact,
                },
                "summary": (
                    f"DQ failure rate {dq_report['failure_percentage']}% ({bad_count}/{dq_report['total_checked']}) "
                    f"exceeds threshold {dq_report['threshold_percentage']}%. Recommended action: {dq_report['recommended_action']}."
                ),
            },
            [
                {
                    "evidence_ref": "EV-INC06-DQ-1",
                    "evidence_type": "dq_rule",
                    "source": "orders",
                    "payload": dq_report,
                },
                {
                    "evidence_ref": "EV-INC06-LOG-1",
                    "evidence_type": "log",
                    "source": "pipeline_logs",
                    "payload": [{"timestamp": l.timestamp, "severity": l.severity, "error_code": l.error_code, "message": l.message} for l in logs],
                },
            ],
        )
        detected_incidents.append(inc)

    db.add(AuditLog(
        audit_id=f"AUD-{uuid.uuid4().hex[:8].upper()}",
        username=triggered_by,
        event_type="DETECTION",
        decision="COMPLETED",
        result=f"Executed 6 deterministic incident rules. Active/updated incidents: {len(detected_incidents)}.",
    ))
    db.commit()

    # Sort deterministically by A6 formula + tie-breaker
    from app.modules.srawan_observability.severity_engine import SEVERITY_RANK
    detected_incidents.sort(
        key=lambda i: (
            -i.priority_score,
            -SEVERITY_RANK.get(i.severity, 0),
            -abs(float((i.business_impact or {}).get("monetary_impact_usd", 0.0))),
            -i.affected_records,
            i.incident_id,
        )
    )
    return [serialize_incident(i) for i in detected_incidents]


def serialize_incident(i: Incident, include_evidence: bool = False) -> Dict[str, Any]:
    data = {
        "incident_id": i.incident_id,
        "run_id": i.run_id,
        "batch_id": i.batch_id,
        "pipeline_name": i.pipeline_name,
        "category": i.category,
        "title": i.title,
        "severity": i.severity,
        "priority_score": i.priority_score,
        "priority_breakdown": i.priority_breakdown,
        "detection_rule": i.detection_rule,
        "affected_stage": i.affected_stage,
        "affected_records": i.affected_records,
        "business_impact": i.business_impact,
        "summary": i.summary,
        "status": i.status,
        "detected_at": i.detected_at.isoformat() if i.detected_at else None,
        "updated_at": i.updated_at.isoformat() if i.updated_at else None,
    }
    if include_evidence:
        data["evidence"] = [
            {
                "evidence_ref": e.evidence_ref,
                "evidence_type": e.evidence_type,
                "source": e.source,
                "payload": e.payload,
                "collected_at": e.collected_at.isoformat() if e.collected_at else None,
            }
            for e in i.evidence_items
        ]
    return data
