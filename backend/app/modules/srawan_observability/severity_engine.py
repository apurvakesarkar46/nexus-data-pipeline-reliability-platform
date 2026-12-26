"""Severity classification and documented incident prioritization formula (A6).

Priority Score Formula (normalized 0.0 - 100.0):
    Score = (0.35 * S_norm) + (0.25 * R_norm) + (0.25 * I_norm) + (0.15 * C_norm)

Where:
    - S_norm (Severity weight, 0-100): Critical=100, High=75, Medium=45, Low=20
    - R_norm (Affected records ratio, 0-100): min(100, (affected_records / 200) * 100)
    - I_norm (Estimated business impact USD, 0-100): min(100, (impact_usd / 15000) * 100)
    - C_norm (Pipeline criticality 1-5, 0-100): (criticality / 5.0) * 100

Tie-breaking order (deterministic):
    1. Higher priority_score
    2. Higher severity rank (Critical > High > Medium > Low)
    3. Higher monetary impact_usd
    4. Higher affected_records count
    5. Lexicographical incident_id (ascending)
"""
from __future__ import annotations

from typing import Any, Dict, Tuple

SEVERITY_SCORES = {
    "Critical": 100.0,
    "High": 75.0,
    "Medium": 45.0,
    "Low": 20.0,
}

SEVERITY_RANK = {
    "Critical": 4,
    "High": 3,
    "Medium": 2,
    "Low": 1,
}


def classify_severity(
    *,
    category: str,
    affected_records: int = 0,
    monetary_impact_usd: float = 0.0,
    pipeline_failed: bool = False,
    failure_rate_pct: float = 0.0,
) -> str:
    if category == "SCHEMA_DRIFT" and pipeline_failed:
        return "Critical"
    if category == "PARTIAL_LOAD" and (pipeline_failed or affected_records >= 100):
        return "Critical"
    if category == "PAYMENT_MISMATCH" and (abs(monetary_impact_usd) >= 5000 or affected_records >= 30):
        return "Critical"
    if pipeline_failed or abs(monetary_impact_usd) >= 2500 or affected_records >= 50:
        return "High"
    if category in ("DUPLICATE_BATCH", "DQ_THRESHOLD_BREACH") and (affected_records >= 10 or failure_rate_pct >= 3.0):
        return "High"
    if affected_records >= 5 or abs(monetary_impact_usd) >= 250:
        return "Medium"
    return "Low"


def calculate_priority_score(
    *,
    severity: str,
    affected_records: int,
    monetary_impact_usd: float,
    pipeline_criticality: float,
) -> Tuple[float, Dict[str, Any]]:
    s_norm = SEVERITY_SCORES.get(severity, 20.0)
    r_norm = min(100.0, (max(0, affected_records) / 200.0) * 100.0)
    i_norm = min(100.0, (abs(float(monetary_impact_usd)) / 15000.0) * 100.0)
    c_norm = min(100.0, (max(1.0, min(5.0, float(pipeline_criticality))) / 5.0) * 100.0)

    weighted_s = 0.35 * s_norm
    weighted_r = 0.25 * r_norm
    weighted_i = 0.25 * i_norm
    weighted_c = 0.15 * c_norm
    total = round(weighted_s + weighted_r + weighted_i + weighted_c, 2)

    breakdown = {
        "formula": "0.35*S_norm + 0.25*R_norm + 0.25*I_norm + 0.15*C_norm",
        "severity_component": round(weighted_s, 2),
        "records_component": round(weighted_r, 2),
        "impact_component": round(weighted_i, 2),
        "criticality_component": round(weighted_c, 2),
        "inputs": {
            "severity": severity,
            "s_norm": round(s_norm, 2),
            "affected_records": affected_records,
            "r_norm": round(r_norm, 2),
            "monetary_impact_usd": round(abs(monetary_impact_usd), 2),
            "i_norm": round(i_norm, 2),
            "pipeline_criticality": pipeline_criticality,
            "c_norm": round(c_norm, 2),
        },
        "normalized_score": total,
        "tie_breaker_rule": "priority_score DESC, severity_rank DESC, monetary_impact_usd DESC, affected_records DESC, incident_id ASC",
    }
    return total, breakdown
