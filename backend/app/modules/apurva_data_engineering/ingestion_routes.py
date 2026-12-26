"""FastAPI routes for Member 1 (Apurva) - Ingestion, Batches, and Schema Contracts."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import settings
from app.database import get_db
from app.models import PipelineBatch, User
from app.schemas import ProcessBatchRequest
from app.modules.apurva_data_engineering.ingestion_engine import ingest_file, load_input_file
from app.modules.apurva_data_engineering.schema_validator import (
    detect_schema_drift,
    load_schema_contract,
)

router = APIRouter(prefix="/api/ingestion", tags=["Ingestion & Data Engineering (Apurva)"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


def _safe_filename(name: str) -> str:
    base = Path(name).name
    return re.sub(r"[^A-Za-z0-9._-]", "_", base)


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_dataset_file(
    file: UploadFile = File(...),
    dataset_type: str = Form("orders"),
    process_immediately: bool = Form(True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a CSV or JSON file into raw upload area and optionally ingest to staging."""
    safe_name = _safe_filename(file.filename or "upload.csv")
    ext = Path(safe_name).suffix.lower()
    if ext not in (".csv", ".json"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Only .csv and .json are allowed.",
        )

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds 10 MB limit.")

    upload_dir = settings.DATA_RAW_DIR / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    saved_path = upload_dir / safe_name
    saved_path.write_bytes(content)

    if not process_immediately:
        return {"status": "UPLOADED", "filename": safe_name, "path": str(saved_path), "dataset_type": dataset_type}

    try:
        result = ingest_file(
            db,
            file_path=saved_path,
            dataset_type=dataset_type,
            ingested_by=current_user.username,
            persist_orders_allow_duplicates=True,
        )
        return result
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/process")
def process_existing_batch(
    payload: ProcessBatchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Process an existing local CSV/JSON file from raw data or scenario folder."""
    if payload.file_path:
        target = Path(payload.file_path).resolve()
        # Security: keep inside DATA_DIR
        try:
            target.relative_to(settings.DATA_DIR.resolve())
        except ValueError:
            raise HTTPException(status_code=403, detail="Access outside data directory is forbidden.")
    elif payload.filename:
        safe = _safe_filename(payload.filename)
        candidate = settings.DATA_RAW_DIR / ("scenarios" if payload.scenario else "") / safe
        target = candidate if candidate.exists() else (settings.DATA_RAW_DIR / safe)
    else:
        default_map = {
            "orders": "orders_batch.csv",
            "payments": "payments_batch.csv",
            "inventory": "inventory_snapshot.csv",
            "pipeline_runs": "pipeline_runs.csv",
            "pipeline_tasks": "pipeline_tasks.csv",
            "pipeline_logs": "pipeline_logs.csv",
            "data_quality": "data_quality_results.csv",
        }
        target = settings.DATA_RAW_DIR / default_map[payload.dataset_type]

    if not target.exists():
        raise HTTPException(status_code=404, detail=f"File not found: {target.name}")

    try:
        return ingest_file(
            db,
            file_path=target,
            dataset_type=payload.dataset_type,
            batch_id=payload.batch_id,
            watermark_ts=payload.watermark_ts or "2026-12-25T23:59:59Z",
            ingested_by=current_user.username,
            persist_orders_allow_duplicates=True,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/batches")
def list_batches(
    dataset_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(PipelineBatch)
    if dataset_type:
        q = q.filter(PipelineBatch.dataset_type == dataset_type)
    batches = q.order_by(PipelineBatch.created_at.desc()).all()
    return [
        {
            "batch_id": b.batch_id,
            "dataset_type": b.dataset_type,
            "source_file": Path(b.source_file).name,
            "source_checksum": b.source_checksum[:16] + "...",
            "full_checksum": b.source_checksum,
            "staging_path": b.staging_path,
            "row_count": b.row_count,
            "valid_row_count": b.valid_row_count,
            "rejected_row_count": b.rejected_row_count,
            "status": b.status,
            "watermark_ts": b.watermark_ts,
            "ingested_by": b.ingested_by,
            "created_at": b.created_at.isoformat() if b.created_at else None,
        }
        for b in batches
    ]


@router.get("/batches/{batch_id}")
def get_batch_detail(
    batch_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    b = db.query(PipelineBatch).filter(PipelineBatch.batch_id == batch_id).first()
    if not b:
        raise HTTPException(status_code=404, detail=f"Batch '{batch_id}' not found.")

    lineage = None
    if b.staging_path:
        lp = Path(b.staging_path).with_suffix(".lineage.json")
        if lp.exists():
            lineage = json.loads(lp.read_text(encoding="utf-8"))

    return {
        "batch_id": b.batch_id,
        "dataset_type": b.dataset_type,
        "source_file": b.source_file,
        "source_checksum": b.source_checksum,
        "staging_path": b.staging_path,
        "row_count": b.row_count,
        "valid_row_count": b.valid_row_count,
        "rejected_row_count": b.rejected_row_count,
        "status": b.status,
        "watermark_ts": b.watermark_ts,
        "ingested_by": b.ingested_by,
        "lineage": lineage,
        "created_at": b.created_at.isoformat() if b.created_at else None,
    }


@router.get("/schema-contract")
def get_schema_contract(current_user: User = Depends(get_current_user)):
    return load_schema_contract()


@router.post("/validate-schema")
def validate_schema_scenario(
    dataset_type: str = "orders",
    filename: str = "inc04_orders_schema_drift.csv",
    current_user: User = Depends(get_current_user),
):
    safe = _safe_filename(filename)
    path = settings.DATA_RAW_DIR / "scenarios" / safe
    if not path.exists():
        path = settings.DATA_RAW_DIR / safe
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Scenario file '{safe}' not found.")
    df = load_input_file(path)
    return detect_schema_drift(df, dataset_type)
