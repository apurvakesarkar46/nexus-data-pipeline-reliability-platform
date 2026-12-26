"""Shared pytest fixtures creating an isolated temporary SQLite DB for deterministic tests."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Ensure AI fallback mode during deterministic tests
os.environ["AI_ENABLED"] = "false"
os.environ["AI_API_KEY"] = ""

from app.config import settings  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.apurva_data_engineering.data_generator import WATERMARK_TS, generate_all_datasets  # noqa: E402
from app.modules.apurva_data_engineering.ingestion_engine import ingest_file  # noqa: E402
from app.modules.srawan_observability.incident_detector import run_all_detections  # noqa: E402
from app.modules.zaid_ai_recovery.recovery_planner import ensure_recovery_plan  # noqa: E402
from app.models import Incident  # noqa: E402
from app.seed import seed_schema_contracts, seed_users  # noqa: E402


@pytest.fixture()
def test_db(tmp_path: Path):
    db_file = tmp_path / "test_nexus.db"
    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSession()
    try:
        seed_users(session)
        seed_schema_contracts(session)
        raw_dir = settings.DATA_RAW_DIR
        if not (raw_dir / "orders_batch.csv").exists():
            generate_all_datasets(raw_dir)
        for dtype, fname in [
            ("pipeline_runs", "pipeline_runs.csv"),
            ("pipeline_tasks", "pipeline_tasks.csv"),
            ("pipeline_logs", "pipeline_logs.csv"),
            ("data_quality", "data_quality_results.csv"),
            ("inventory", "inventory_snapshot.csv"),
        ]:
            ingest_file(
                session, file_path=raw_dir / fname, dataset_type=dtype,
                watermark_ts=WATERMARK_TS, ingested_by="pytest", enforce_idempotency=False,
            )
        ingest_file(
            session, file_path=raw_dir / "orders_batch.csv", dataset_type="orders",
            batch_id="BATCH-ORD-TEST", watermark_ts=WATERMARK_TS, ingested_by="pytest",
            enforce_idempotency=False, persist_orders_allow_duplicates=True,
        )
        ingest_file(
            session, file_path=raw_dir / "payments_batch.csv", dataset_type="payments",
            batch_id="BATCH-PAY-TEST", watermark_ts=WATERMARK_TS, ingested_by="pytest",
            enforce_idempotency=False,
        )
        run_all_detections(session, triggered_by="pytest")
        for inc in session.query(Incident).all():
            ensure_recovery_plan(session, inc)
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(test_db):
    def override_get_db():
        try:
            yield test_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers(client):
    resp = client.post("/api/auth/login", json={"username": "admin", "password": os.getenv("DEMO_ADMIN_PASSWORD", "NexusAdmin@2026")})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
