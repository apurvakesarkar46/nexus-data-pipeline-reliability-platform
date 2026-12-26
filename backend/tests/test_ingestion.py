"""Unit & integration tests for Member 1 (Apurva) - Ingestion, staging, schema contract."""
from __future__ import annotations

from pathlib import Path
import pytest

from app.config import settings
from app.modules.apurva_data_engineering.batch_manager import compute_file_checksum
from app.modules.apurva_data_engineering.ingestion_engine import ingest_file, load_input_file
from app.modules.apurva_data_engineering.schema_validator import detect_schema_drift


def test_supported_csv_loads_and_preserves_raw():
    orders_path = settings.DATA_RAW_DIR / "orders_batch.csv"
    before_hash = compute_file_checksum(orders_path)
    df = load_input_file(orders_path)
    assert len(df) >= 500
    assert compute_file_checksum(orders_path) == before_hash


def test_invalid_file_extension_rejected(tmp_path: Path):
    bad = tmp_path / "invalid.txt"
    bad.write_text("hello", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported file type"):
        load_input_file(bad)


def test_json_ingestion_supported(tmp_path: Path, test_db):
    jf = tmp_path / "sample_orders.json"
    jf.write_text(
        '[{"order_id":"ORD-J1","customer_id":"CUST-0001","product_id":"PROD-001",'
        '"order_date":"2026-12-26T10:00:00Z","quantity":2,"unit_price":49.99,"discount":0.0,"source_system":"web_store"}]',
        encoding="utf-8",
    )
    res = ingest_file(test_db, file_path=jf, dataset_type="orders", batch_id="BATCH-JSON-01", ingested_by="pytest")
    assert res["status"] == "LOADED"
    assert res["inserted_rows"] == 1
    assert Path(res["staging_file"]).exists()
    assert Path(res["lineage_file"]).exists()


def test_schema_drift_detects_all_four_drift_types():
    drift_path = settings.DATA_RAW_DIR / "scenarios" / "inc04_orders_schema_drift.csv"
    df = load_input_file(drift_path)
    report = detect_schema_drift(df, "orders")
    assert report["has_drift"] is True
    assert "promo_code" in report["added_columns"]
    assert "discount" in report["removed_columns"]
    assert report["renamed_columns"].get("product_id") == "sku_id"
    assert any(tc["column"] == "unit_price" for tc in report["type_changed_columns"])
