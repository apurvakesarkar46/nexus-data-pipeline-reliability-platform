"""Batch identification, checksum verification, idempotency registry (A1), and watermark tracking (A3)."""
from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from app.models import PipelineBatch


def compute_file_checksum(file_path: Path) -> str:
    sha = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            sha.update(chunk)
    return sha.hexdigest()


def generate_batch_id(dataset_type: str, seed_hint: Optional[str] = None) -> str:
    prefix = dataset_type.upper()[:4]
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = hashlib.sha1(seed_hint.encode("utf-8")).hexdigest()[:6].upper() if seed_hint else uuid.uuid4().hex[:6].upper()
    return f"BATCH-{prefix}-{date_part}-{suffix}"


def build_idempotency_key(dataset_type: str, checksum: str, logical_batch_id: Optional[str] = None) -> str:
    base = f"{dataset_type}:{checksum}:{logical_batch_id or ''}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()


def check_existing_batch(db: Session, idempotency_key: str) -> Optional[PipelineBatch]:
    """Return existing processed batch if this exact idempotency key was already ingested."""
    return db.query(PipelineBatch).filter(PipelineBatch.idempotency_key == idempotency_key).first()


def register_batch(
    db: Session,
    *,
    batch_id: str,
    dataset_type: str,
    source_file: str,
    source_checksum: str,
    idempotency_key: str,
    row_count: int = 0,
    valid_row_count: int = 0,
    rejected_row_count: int = 0,
    staging_path: Optional[str] = None,
    status: str = "STAGED",
    watermark_ts: Optional[str] = None,
    ingested_by: str = "system",
) -> PipelineBatch:
    batch = PipelineBatch(
        batch_id=batch_id,
        dataset_type=dataset_type,
        source_file=source_file,
        source_checksum=source_checksum,
        idempotency_key=idempotency_key,
        row_count=row_count,
        valid_row_count=valid_row_count,
        rejected_row_count=rejected_row_count,
        staging_path=staging_path,
        status=status,
        watermark_ts=watermark_ts,
        ingested_by=ingested_by,
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    return batch


def get_last_watermark(db: Session, dataset_type: str, default_ts: str = "2026-12-25T23:59:59Z") -> str:
    latest = (
        db.query(PipelineBatch)
        .filter(
            PipelineBatch.dataset_type == dataset_type,
            PipelineBatch.watermark_ts.isnot(None),
            PipelineBatch.status.in_(["LOADED", "STAGED"]),
        )
        .order_by(PipelineBatch.watermark_ts.desc())
        .first()
    )
    return latest.watermark_ts if latest and latest.watermark_ts else default_ts
