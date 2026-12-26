"""Tests for payment reconciliation accuracy (INC-03)."""
from __future__ import annotations

from app.modules.srawan_observability.reconciliation_engine import reconcile_orders_and_payments


def test_payment_reconciliation_exact_counts_and_variance(test_db):
    recon = reconcile_orders_and_payments(test_db)
    assert recon["is_reconciled"] is False
    assert recon["missing_payment_count"] == 28
    assert recon["failed_payment_count"] == 12
    assert recon["mismatched_amount_count"] == 20
    assert recon["duplicate_payment_extra_rows"] == 8
    assert recon["monetary_variance_usd"] > 0
    assert round(recon["expected_total_usd"] - recon["collected_unique_total_usd"], 2) == recon["monetary_variance_usd"]
