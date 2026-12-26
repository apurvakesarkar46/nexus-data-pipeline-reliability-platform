"""Source-to-staging manager preserving immutable raw files and normalizing records."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Tuple

import pandas as pd

from app.config import settings


def normalize_dataframe(df: pd.DataFrame, dataset_type: str) -> pd.DataFrame:
    """Normalize column names, trim strings, standardize casing, and compute derived fields."""
    norm = df.copy()
    norm.columns = [str(c).strip().lower() for c in norm.columns]

    for col in norm.select_dtypes(include=["object"]).columns:
        norm[col] = norm[col].astype(str).str.strip()
        norm.loc[norm[col].isin(["nan", "None", "NULL", "null"]), col] = ""

    if dataset_type == "orders":
        if "source_system" in norm.columns:
            norm["source_system"] = norm["source_system"].str.lower()
        for num_col in ("quantity", "unit_price", "discount"):
            if num_col in norm.columns:
                norm[num_col] = pd.to_numeric(norm[num_col], errors="coerce")
    elif dataset_type == "payments":
        if "payment_status" in norm.columns:
            norm["payment_status"] = norm["payment_status"].str.upper()
        if "amount" in norm.columns:
            norm["amount"] = pd.to_numeric(norm["amount"], errors="coerce")
    elif dataset_type == "inventory":
        if "available_quantity" in norm.columns:
            norm["available_quantity"] = pd.to_numeric(norm["available_quantity"], errors="coerce")

    return norm


def write_to_staging(
    df: pd.DataFrame,
    batch_id: str,
    dataset_type: str,
    source_file: str,
    checksum: str,
    staging_dir: Path | None = None,
) -> Tuple[Path, Path]:
    """Write normalized batch and lineage metadata into separate staging area without modifying raw files."""
    target_dir = Path(staging_dir or settings.DATA_STAGING_DIR) / dataset_type
    target_dir.mkdir(parents=True, exist_ok=True)

    staged_file = target_dir / f"{batch_id}.csv"
    df.to_csv(staged_file, index=False)

    lineage_file = target_dir / f"{batch_id}.lineage.json"
    lineage = {
        "batch_id": batch_id,
        "dataset_type": dataset_type,
        "raw_source_file": str(source_file),
        "raw_source_checksum": checksum,
        "raw_file_modified": False,
        "staging_file": str(staged_file),
        "row_count": int(len(df)),
        "columns": list(df.columns),
        "staged_at": datetime.now(timezone.utc).isoformat(),
    }
    lineage_file.write_text(json.dumps(lineage, indent=2), encoding="utf-8")
    return staged_file, lineage_file
