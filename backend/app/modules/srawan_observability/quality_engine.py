"""Deterministic data quality evaluation engine (INC-06)."""
from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models import OrderRecord


def evaluate_order_quality(
    db: Session,
    max_failure_rate: float = 0.03,
    batch_id: str | None = None,
) -> Dict[str, Any]:
    """Check active (non-quarantined) order records for invalid dates, missing FKs, and negative quantities."""
    q = db.query(OrderRecord).filter(OrderRecord.is_quarantined.is_(False))
    if batch_id:
        q = q.filter(OrderRecord.batch_id == batch_id)
    rows = q.all()

    total = len(rows)
    invalid_rows = [r for r in rows if not r.is_valid]
    neg_qty = [r for r in invalid_rows if "negative_or_zero_quantity" in (r.validation_errors or "")]
    bad_date = [r for r in invalid_rows if "invalid_order_date" in (r.validation_errors or "")]
    missing_fk = [
        r for r in invalid_rows
        if "missing_customer_id" in (r.validation_errors or "")
        or "invalid_product_fk" in (r.validation_errors or "")
    ]

    failure_rate = round((len(invalid_rows) / total), 4) if total > 0 else 0.0
    breached = failure_rate > max_failure_rate

    samples: List[dict] = [
        {
            "row_id": r.id,
            "order_id": r.order_id,
            "batch_id": r.batch_id,
            "product_id": r.product_id,
            "order_date": r.order_date,
            "quantity": r.quantity,
            "errors": r.validation_errors,
        }
        for r in invalid_rows[:20]
    ]

    recommendation = (
        "QUARANTINE" if breached and failure_rate <= 0.15 else ("STOP_BATCH" if breached else "ACCEPT")
    )

    return {
        "total_checked": total,
        "invalid_count": len(invalid_rows),
        "valid_count": total - len(invalid_rows),
        "failure_rate": failure_rate,
        "failure_percentage": round(failure_rate * 100, 2),
        "threshold_percentage": round(max_failure_rate * 100, 2),
        "threshold_breached": breached,
        "breakdown": {
            "negative_or_zero_quantity": len(neg_qty),
            "invalid_order_date": len(bad_date),
            "missing_or_invalid_fk": len(missing_fk),
        },
        "affected_products": sorted({r.product_id for r in invalid_rows if r.product_id})[:15],
        "recommended_action": recommendation,
        "invalid_samples": samples,
    }
