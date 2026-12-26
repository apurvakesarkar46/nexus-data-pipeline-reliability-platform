"""Deterministic payment-to-order reconciliation engine (INC-03)."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models import OrderRecord, PaymentRecord


def reconcile_orders_and_payments(
    db: Session,
    tolerance_usd: float = 1.00,
    order_batch_id: str | None = None,
    payment_batch_id: str | None = None,
) -> Dict[str, Any]:
    """Compare unique valid non-late orders against payment records deterministically.

    Reports exact:
    - missing_payment_orders
    - failed_payment_orders
    - mismatched_amount_orders
    - duplicate_payment_orders
    - expected_total_usd vs collected_unique_total_usd vs monetary variance
    """
    oq = db.query(OrderRecord).filter(
        OrderRecord.is_valid.is_(True),
        OrderRecord.is_quarantined.is_(False),
        OrderRecord.is_late.is_(False),
    )
    if order_batch_id:
        oq = oq.filter(OrderRecord.batch_id == order_batch_id)

    # Deduplicate by order_id keeping first occurrence as expected payable order
    expected_orders: Dict[str, OrderRecord] = {}
    for o in oq.order_by(OrderRecord.id.asc()).all():
        if o.order_id not in expected_orders:
            expected_orders[o.order_id] = o

    pq = db.query(PaymentRecord)
    if payment_batch_id:
        pq = pq.filter(PaymentRecord.batch_id == payment_batch_id)
    payments_by_order: Dict[str, List[PaymentRecord]] = defaultdict(list)
    for p in pq.order_by(PaymentRecord.id.asc()).all():
        payments_by_order[p.order_id].append(p)

    missing_refs: List[dict] = []
    failed_refs: List[dict] = []
    mismatched_refs: List[dict] = []
    duplicate_refs: List[dict] = []

    expected_total = 0.0
    collected_unique_total = 0.0
    collected_gross_total = 0.0
    duplicate_overbill_total = 0.0

    for oid, ord_obj in expected_orders.items():
        ord_amt = round(float(ord_obj.total_amount or 0.0), 2)
        expected_total += ord_amt

        order_payments = payments_by_order.get(oid, [])
        success_payments = [p for p in order_payments if p.payment_status == "SUCCESS"]

        for sp in success_payments:
            collected_gross_total += float(sp.amount or 0.0)

        if not order_payments:
            missing_refs.append({"order_id": oid, "expected_amount": ord_amt, "status": "MISSING_PAYMENT"})
        elif len(success_payments) == 0:
            failed_refs.append({
                "order_id": oid,
                "expected_amount": ord_amt,
                "payment_status": order_payments[0].payment_status,
                "payment_id": order_payments[0].payment_id,
            })
        else:
            primary_pay = success_payments[0]
            pay_amt = round(float(primary_pay.amount or 0.0), 2)
            collected_unique_total += pay_amt
            diff = round(ord_amt - pay_amt, 2)
            if abs(diff) > tolerance_usd:
                mismatched_refs.append({
                    "order_id": oid,
                    "payment_id": primary_pay.payment_id,
                    "expected_amount": ord_amt,
                    "paid_amount": pay_amt,
                    "difference_usd": diff,
                })
            if len(success_payments) > 1:
                extra_amt = round(sum(float(p.amount or 0.0) for p in success_payments[1:]), 2)
                duplicate_overbill_total += extra_amt
                duplicate_refs.append({
                    "order_id": oid,
                    "payment_ids": [p.payment_id for p in success_payments],
                    "duplicate_count": len(success_payments) - 1,
                    "extra_billed_usd": extra_amt,
                })

    expected_total = round(expected_total, 2)
    collected_unique_total = round(collected_unique_total, 2)
    collected_gross_total = round(collected_gross_total, 2)
    duplicate_overbill_total = round(duplicate_overbill_total, 2)
    # Net variance between expected revenue and unique collected payments
    variance_usd = round(expected_total - collected_unique_total, 2)
    gross_variance_usd = round(expected_total - collected_gross_total, 2)

    return {
        "expected_order_count": len(expected_orders),
        "unique_successful_payments": len(expected_orders) - len(missing_refs) - len(failed_refs),
        "missing_payment_count": len(missing_refs),
        "failed_payment_count": len(failed_refs),
        "mismatched_amount_count": len(mismatched_refs),
        "duplicate_payment_order_count": len(duplicate_refs),
        "duplicate_payment_extra_rows": sum(r["duplicate_count"] for r in duplicate_refs),
        "expected_total_usd": expected_total,
        "collected_unique_total_usd": collected_unique_total,
        "collected_gross_total_usd": collected_gross_total,
        "duplicate_overbill_usd": duplicate_overbill_total,
        "monetary_variance_usd": variance_usd,
        "gross_variance_usd": gross_variance_usd,
        "tolerance_usd": tolerance_usd,
        "is_reconciled": (
            abs(variance_usd) <= tolerance_usd
            and len(missing_refs) == 0
            and len(duplicate_refs) == 0
            and len(mismatched_refs) == 0
        ),
        "missing_samples": missing_refs[:15],
        "failed_samples": failed_refs[:15],
        "mismatched_samples": mismatched_refs[:15],
        "duplicate_samples": duplicate_refs[:15],
    }
