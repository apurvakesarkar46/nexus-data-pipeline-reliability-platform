"""Deterministic duplicate record detector using documented business keys."""
from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models import OrderRecord, PaymentRecord


def detect_duplicate_orders(db: Session, batch_id: str | None = None) -> Dict[str, Any]:
    """Identify duplicate order_id business keys deterministically."""
    q = db.query(OrderRecord)
    if batch_id:
        q = q.filter(OrderRecord.batch_id == batch_id)
    orders = q.filter(OrderRecord.is_quarantined.is_(False)).all()

    counts = Counter(o.order_id for o in orders)
    duplicate_keys = {k: v for k, v in counts.items() if v > 1}
    extra_rows = sum(v - 1 for v in duplicate_keys.values())

    # Estimate revenue overstatement from duplicate orders
    dup_value = 0.0
    seen = set()
    sample_records: List[dict] = []
    for o in orders:
        if o.order_id in duplicate_keys:
            if o.order_id in seen:
                dup_value += float(o.total_amount or 0.0)
                if len(sample_records) < 20:
                    sample_records.append({
                        "row_id": o.id,
                        "order_id": o.order_id,
                        "batch_id": o.batch_id,
                        "product_id": o.product_id,
                        "total_amount": round(float(o.total_amount or 0.0), 2),
                    })
            else:
                seen.add(o.order_id)

    return {
        "business_key": "order_id",
        "total_rows_checked": len(orders),
        "unique_keys": len(counts),
        "duplicate_key_count": len(duplicate_keys),
        "duplicate_extra_rows": extra_rows,
        "duplicate_revenue_overstatement_usd": round(dup_value, 2),
        "duplicate_keys_sample": sorted(duplicate_keys.keys())[:25],
        "sample_duplicate_records": sample_records,
    }


def detect_duplicate_payments(db: Session, batch_id: str | None = None) -> Dict[str, Any]:
    q = db.query(PaymentRecord)
    if batch_id:
        q = q.filter(PaymentRecord.batch_id == batch_id)
    payments = q.filter(PaymentRecord.payment_status == "SUCCESS").all()
    counts = Counter(p.order_id for p in payments)
    dup_order_ids = {k: v for k, v in counts.items() if v > 1}
    return {
        "business_key": "order_id (SUCCESS payments)",
        "duplicate_order_refs": dup_order_ids,
        "duplicate_payment_count": sum(v - 1 for v in dup_order_ids.values()),
    }
