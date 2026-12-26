"""Clearly labelled deterministic fallback/demo engine grounded in exact evidence.

Used automatically whenever:
- AI_ENABLED=false
- AI_API_KEY is not configured
- External AI provider times out, is unreachable, or returns malformed JSON
"""
from __future__ import annotations

from typing import Any, Dict, List


def generate_fallback_diagnosis(context: Dict[str, Any]) -> Dict[str, Any]:
    inc_id = context["incident_id"]
    category = context.get("category", "UNKNOWN")
    impact = context.get("business_impact", {})
    evidence_refs: List[str] = context.get("evidence_refs", [])
    stage = context.get("affected_stage", "unknown")

    # Safety rule: if evidence is insufficient, report "Needs Investigation"
    if not evidence_refs:
        return {
            "incident_id": inc_id,
            "summary": f"Insufficient source evidence available to diagnose {inc_id} at stage '{stage}'.",
            "evidence_refs": [],
            "likely_cause": "Needs Investigation: No supporting logs, metrics, or rule evidence were found.",
            "diagnostic_checks": [
                "Verify pipeline_logs ingestion for this run_id.",
                "Inspect staging batch lineage and checksum files.",
            ],
            "recommended_actions": [
                "Pause automated retries until source evidence is collected.",
                "Assign a Data Reliability Engineer to inspect raw run logs.",
            ],
            "risks": ["Acting without verified evidence may corrupt downstream reporting."],
            "expected_outcomes": ["Complete evidence bundle attached before recovery planning."],
            "approval_requirements": ["Human approval required for all recovery actions."],
            "confidence": "Needs Investigation",
        }

    if category == "PARTIAL_LOAD":
        missing = impact.get("missing_order_count", 0)
        loaded = impact.get("loaded_order_count", 0)
        source = impact.get("source_order_count", 0)
        rev = impact.get("estimated_revenue_at_risk_usd", 0.0)
        return {
            "incident_id": inc_id,
            "summary": f"Partial pipeline load detected: {loaded} of {source} rows loaded ({missing} missing), placing ${rev:,.2f} of estimated revenue at risk.",
            "evidence_refs": evidence_refs,
            "likely_cause": f"Hypothesis (evidence-backed): Database write interruption (DB_CONN_RESET) during stage '{stage}' committed a partial batch before failing.",
            "diagnostic_checks": [
                "Confirm staging CSV contains all 500 source rows untouched.",
                "Verify downstream stages (reconcile_payments, publish_dashboard) remained SKIPPED.",
                "Check target database lock/connection timeout logs.",
            ],
            "recommended_actions": [
                "Keep downstream stages blocked until load_target completes.",
                "Run approved idempotent partial_batch_replay from verified staging batch into recovery target.",
                "Re-run row count completeness verification (500/500 expected).",
            ],
            "risks": [
                "Naive rerun without idempotency could duplicate the 320 already-loaded rows.",
                "Dashboard revenue remains understated until replay is verified.",
            ],
            "expected_outcomes": [
                f"Restore all {missing} missing rows into recovery output without duplicating existing {loaded} rows.",
            ],
            "approval_requirements": [
                "Explicit human approval required before executing partial_batch_replay.",
            ],
            "confidence": "High",
        }

    if category == "DUPLICATE_BATCH":
        dup_rows = impact.get("duplicate_order_count", 0)
        dup_keys = impact.get("duplicate_unique_keys", 0)
        overstmt = impact.get("duplicate_revenue_overstatement_usd", 0.0)
        return {
            "incident_id": inc_id,
            "summary": f"Duplicate retry batch inserted {dup_rows} extra rows across {dup_keys} order_id keys, overstating revenue by ${overstmt:,.2f}.",
            "evidence_refs": evidence_refs,
            "likely_cause": "Hypothesis (evidence-backed): Upstream timeout triggered an automatic retry without checking the processed-batch idempotency key registry.",
            "diagnostic_checks": [
                "Inspect batch checksum history in pipeline_batches table.",
                "Verify business key uniqueness on order_id in active staging table.",
            ],
            "recommended_actions": [
                "Execute approved deduplicate_staging_batch keeping the earliest authoritative record per order_id.",
                "Enable idempotency_key enforcement prior to future retries.",
                "Re-run duplicate key count check (target: 0 duplicate keys).",
            ],
            "risks": [
                "Double-counted orders distort Gross Revenue, Order Volume, and AOV metrics.",
            ],
            "expected_outcomes": [
                f"Remove {dup_rows} redundant staging rows while preserving original raw files unchanged.",
            ],
            "approval_requirements": [
                "Human approval required before modifying staging batch state via deduplication.",
            ],
            "confidence": "High",
        }

    if category == "PAYMENT_MISMATCH":
        missing = impact.get("missing_payment_count", 0)
        failed = impact.get("failed_payment_count", 0)
        mismatched = impact.get("mismatched_amount_count", 0)
        dups = impact.get("duplicate_payment_count", 0)
        var = impact.get("payment_amount_difference_usd", 0.0)
        return {
            "incident_id": inc_id,
            "summary": f"Payment reconciliation variance is ${var:,.2f}: {missing} missing, {failed} failed, {mismatched} mismatched amounts, and {dups} duplicate payments.",
            "evidence_refs": evidence_refs,
            "likely_cause": "Hypothesis (evidence-backed): Gateway webhook drop or settlement fee deduction caused payment totals and statuses to diverge from completed orders.",
            "diagnostic_checks": [
                "Cross-check missing order_ids against payment gateway settlement export.",
                "Review duplicate SUCCESS payments for potential double-billing refunds.",
                "Confirm fee deduction rules on mismatched amount orders.",
            ],
            "recommended_actions": [
                "Generate approved payment_reconciliation_flag report separating missing, failed, mismatched, and duplicate refs.",
                "Route duplicate payment references to Finance for review.",
                "Hold Finance Close dashboard publication until variance is explained.",
            ],
            "risks": [
                "Never auto-alter payment amounts or mark unpaid orders as settled.",
                "Unresolved variance compromises cash reconciliation and financial reporting.",
            ],
            "expected_outcomes": [
                "100% of discrepant order-payment pairs quarantined/flagged for auditable finance review.",
            ],
            "approval_requirements": [
                "Human approval required to flag and isolate reconciliation exceptions.",
            ],
            "confidence": "High",
        }

    if category == "SCHEMA_DRIFT":
        added = impact.get("added_columns", [])
        removed = impact.get("removed_columns", [])
        renamed = impact.get("renamed_columns", {})
        tchg = impact.get("type_changed_columns", [])
        return {
            "incident_id": inc_id,
            "summary": f"Upstream schema drift halted ingestion: renamed={renamed}, removed={removed}, added={added}, type_changed={tchg}.",
            "evidence_refs": evidence_refs,
            "likely_cause": "Hypothesis (evidence-backed): Upstream producer deployed a breaking payload change without bumping the schema_contract.json version.",
            "diagnostic_checks": [
                "Compare incoming header names and inferred types against schema_contract.json v1.0.0.",
                "Verify currency formatting change on unit_price (float expected, string received).",
            ],
            "recommended_actions": [
                "Block direct load into target warehouse to avoid silent NULL corruption.",
                "Run approved schema_contract_alignment simulation to map aliases and cast sanitized types into a recovery copy.",
                "Coordinate with upstream team to restore contract or release v2.0.0.",
            ],
            "risks": [
                "Bypassing schema checks silently writes NULLs to product_id and breaks revenue joins.",
            ],
            "expected_outcomes": [
                "Validated recovery output conforming to schema_contract.json v1.0.0.",
            ],
            "approval_requirements": [
                "Human approval required before applying compatibility mapping simulation.",
            ],
            "confidence": "High",
        }

    if category == "LATE_ARRIVING_DATA":
        delayed = impact.get("delayed_records", 0)
        wm = impact.get("watermark_ts", "unknown")
        rev = impact.get("delayed_revenue_usd", 0.0)
        return {
            "incident_id": inc_id,
            "summary": f"{delayed} late-arriving records detected earlier than watermark {wm}, affecting ${rev:,.2f} of historical revenue.",
            "evidence_refs": evidence_refs,
            "likely_cause": "Hypothesis (evidence-backed): Offline POS retail store sync delay caused historical orders to land after the daily watermark closed.",
            "diagnostic_checks": [
                "Confirm all delayed event dates fall within the configured 7-day backfill window.",
                "Verify no duplicate order_ids exist against already loaded historical partitions.",
            ],
            "recommended_actions": [
                "Execute approved controlled late_data_backfill into a separate recovery partition without reloading full history.",
                "Re-verify historical daily partition totals after backfill.",
            ],
            "risks": [
                "Ignoring late records leaves prior days' revenue permanently understated.",
                "Reloading all history risks unnecessary compute cost and regressions.",
            ],
            "expected_outcomes": [
                f"Safely integrate {delayed} late records into incremental backfill output.",
            ],
            "approval_requirements": [
                "Human approval required before executing late_data_backfill.",
            ],
            "confidence": "High",
        }

    # INC-06: DQ_THRESHOLD_BREACH
    inv = impact.get("invalid_records", 0)
    pct = impact.get("failure_percentage", 0.0)
    thr = impact.get("threshold_percentage", 3.0)
    bd = impact.get("breakdown", {})
    return {
        "incident_id": inc_id,
        "summary": f"Data-quality failure rate reached {pct}% ({inv} invalid rows), breaching the {thr}% threshold.",
        "evidence_refs": evidence_refs,
        "likely_cause": f"Hypothesis (evidence-backed): Source validation gap emitted bad records: {bd}.",
        "diagnostic_checks": [
            "Inspect sample rows failing positive_quantity, valid_iso_order_date, and FK checks.",
            "Confirm whether invalid records originate from a single source_system.",
        ],
        "recommended_actions": [
            "Execute approved quarantine_invalid_records to isolate invalid rows into data/recovery/quarantine.",
            "Retain valid records for downstream analytics without modifying the raw CSV.",
            "Re-run data-quality evaluation to verify active batch failure rate drops to 0.0%.",
        ],
        "risks": [
            "Accepting invalid rows corrupts unit counts, date aggregations, and product joins.",
        ],
        "expected_outcomes": [
            f"Isolate all {inv} invalid rows into quarantine and bring active batch quality below {thr}%.",
        ],
        "approval_requirements": [
            "Explicit human approval required before quarantining staging records.",
        ],
        "confidence": "High",
    }
