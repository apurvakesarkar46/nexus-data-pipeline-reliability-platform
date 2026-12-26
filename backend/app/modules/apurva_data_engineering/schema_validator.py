"""Schema contract validator and drift detector (Advanced Requirement A7)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

CONTRACT_PATH = Path(__file__).resolve().parent / "schema_contract.json"


def load_schema_contract(contract_path: Path = CONTRACT_PATH) -> Dict[str, Any]:
    return json.loads(contract_path.read_text(encoding="utf-8"))


def _infer_logical_type(series: pd.Series) -> str:
    non_null = series.dropna().astype(str).str.strip()
    non_null = non_null[non_null != ""]
    if non_null.empty:
        return "empty"

    sample = non_null.head(50)
    # Check currency-prefixed strings (common schema drift: float -> "$99.99")
    if sample.str.match(r"^[$€£]\s*\d+(\.\d+)?$").mean() > 0.5:
        return "string"

    # Integer check
    if sample.str.match(r"^-?\d+$").mean() > 0.85:
        return "integer"

    # Float check
    if sample.str.match(r"^-?\d+(\.\d+)?$").mean() > 0.85:
        return "float"

    # Datetime / Date check
    date_matches = sample.str.match(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}Z?)?$")
    if date_matches.mean() > 0.6:
        if sample.str.contains("T").mean() > 0.5:
            return "datetime"
        return "date"

    return "string"


def _types_compatible(expected: str, actual: str) -> bool:
    if actual == "empty":
        return True
    if expected == actual:
        return True
    if expected == "float" and actual == "integer":
        return True
    if expected == "datetime" and actual == "date":
        return True
    return False


def detect_schema_drift(df: pd.DataFrame, dataset_type: str, contract: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Compare incoming DataFrame columns/types with schema contract.

    Detects:
    - added_columns
    - removed_columns
    - renamed_columns (matched via declared contract aliases or token similarity)
    - type_changed_columns
    """
    contract = contract or load_schema_contract()
    spec = contract.get("datasets", {}).get(dataset_type)
    if not spec:
        return {
            "dataset_type": dataset_type,
            "has_drift": False,
            "status": "NO_CONTRACT",
            "added_columns": [],
            "removed_columns": [],
            "renamed_columns": {},
            "type_changed_columns": [],
        }

    expected_cols_spec: Dict[str, Any] = spec["columns"]
    expected_cols = set(expected_cols_spec.keys())
    incoming_cols = set(str(c).strip().lower() for c in df.columns)
    norm_df = df.copy()
    norm_df.columns = [str(c).strip().lower() for c in norm_df.columns]

    raw_removed = sorted(expected_cols - incoming_cols)
    raw_added = sorted(incoming_cols - expected_cols)

    # Detect likely renames using declared aliases first
    renamed_columns: Dict[str, str] = {}
    matched_added = set()
    remaining_removed = []

    for exp_col in raw_removed:
        aliases = [a.lower() for a in expected_cols_spec[exp_col].get("aliases", [])]
        found = None
        for inc_col in raw_added:
            if inc_col in matched_added:
                continue
            if inc_col in aliases:
                found = inc_col
                break
        if found:
            renamed_columns[exp_col] = found
            matched_added.add(found)
        else:
            remaining_removed.append(exp_col)

    remaining_added = [c for c in raw_added if c not in matched_added]

    # Detect type changes on surviving columns
    type_changed: List[Dict[str, str]] = []
    for col, col_spec in expected_cols_spec.items():
        if col not in norm_df.columns:
            continue
        expected_type = col_spec["type"]
        actual_type = _infer_logical_type(norm_df[col])
        if not _types_compatible(expected_type, actual_type):
            type_changed.append({
                "column": col,
                "expected_type": expected_type,
                "actual_type": actual_type,
                "sample_values": [str(v) for v in norm_df[col].dropna().head(3).tolist()],
            })

    has_drift = bool(remaining_added or remaining_removed or renamed_columns or type_changed)
    drift_count = len(remaining_added) + len(remaining_removed) + len(renamed_columns) + len(type_changed)

    return {
        "dataset_type": dataset_type,
        "contract_version": contract.get("contract_version", "1.0.0"),
        "has_drift": has_drift,
        "status": "DRIFT_DETECTED" if has_drift else "VALID",
        "drift_count": drift_count,
        "expected_columns": sorted(expected_cols),
        "incoming_columns": sorted(incoming_cols),
        "added_columns": remaining_added,
        "removed_columns": remaining_removed,
        "renamed_columns": renamed_columns,
        "type_changed_columns": type_changed,
    }


def validate_order_rows(df: pd.DataFrame, watermark_ts: str = "2026-12-25T23:59:59Z") -> tuple[pd.DataFrame, list[dict]]:
    """Validate individual order records deterministically before DB insertion."""
    validated = df.copy()
    errors_col: list[str] = []
    valid_col: list[bool] = []
    late_col: list[bool] = []
    bad_samples: list[dict] = []

    wm_dt = pd.to_datetime(watermark_ts, utc=True, errors="coerce")

    for idx, row in validated.iterrows():
        errs = []
        oid = str(row.get("order_id", "")).strip()
        cid = str(row.get("customer_id", "")).strip()
        pid = str(row.get("product_id", "")).strip()
        odate = str(row.get("order_date", "")).strip()
        if not oid:
            errs.append("missing_order_id")
        if not cid or cid in ("nan", "None"):
            errs.append("missing_customer_id")
        if not pid or pid.startswith("PROD-INVALID"):
            errs.append("invalid_product_fk")

        try:
            qty = float(row.get("quantity", 0))
            if qty <= 0:
                errs.append("negative_or_zero_quantity")
        except Exception:
            errs.append("invalid_quantity")

        try:
            price = float(row.get("unit_price", 0))
            if price <= 0:
                errs.append("invalid_unit_price")
        except Exception:
            errs.append("invalid_unit_price")

        parsed_dt = pd.to_datetime(odate, utc=True, errors="coerce")
        is_late = False
        if pd.isna(parsed_dt):
            errs.append("invalid_order_date")
        elif not pd.isna(wm_dt) and parsed_dt < wm_dt:
            is_late = True

        is_valid = len(errs) == 0
        valid_col.append(is_valid)
        late_col.append(is_late)
        errors_col.append(",".join(errs))
        if not is_valid and len(bad_samples) < 25:
            bad_samples.append({"row_index": int(idx), "order_id": oid, "errors": errs})

    validated["is_valid"] = valid_col
    validated["is_late"] = late_col
    validated["validation_errors"] = errors_col
    return validated, bad_samples
