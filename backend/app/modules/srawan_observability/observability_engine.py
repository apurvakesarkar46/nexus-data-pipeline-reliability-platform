"""Pipeline observability engine and DAG dependency-aware stage analyzer (A2)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models import PipelineLog, PipelineRun, PipelineTask

CONFIG_PATH = Path(__file__).resolve().parents[1] / "apurva_data_engineering" / "pipeline_config.json"


def load_pipeline_config() -> Dict[str, Any]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def analyze_dependencies(pipeline_name: str, failed_stage: str) -> Dict[str, Any]:
    """A2: Identify downstream stages blocked by failure and recommend exact restart point."""
    cfg = load_pipeline_config()
    dag = cfg.get("pipeline_dag", {}).get(pipeline_name)
    if not dag:
        return {
            "pipeline_name": pipeline_name,
            "failed_stage": failed_stage,
            "upstream_stages": [],
            "blocked_downstream_stages": [],
            "safe_restart_point": failed_stage,
        }

    stages = dag["stages"]
    deps = dag["dependencies"]

    blocked = set()
    queue = [failed_stage]
    while queue:
        curr = queue.pop(0)
        for st, reqs in deps.items():
            if curr in reqs and st not in blocked:
                blocked.add(st)
                queue.append(st)

    upstream = deps.get(failed_stage, [])
    return {
        "pipeline_name": pipeline_name,
        "all_stages": stages,
        "failed_stage": failed_stage,
        "upstream_stages": upstream,
        "blocked_downstream_stages": [s for s in stages if s in blocked],
        "safe_restart_point": failed_stage,
        "note": f"Do not execute downstream stages ({', '.join(sorted(blocked)) or 'none'}) until '{failed_stage}' completes verification.",
    }


def get_consolidated_runs(db: Session) -> List[Dict[str, Any]]:
    """Build consolidated run views with task summaries, count gaps, and failure stage."""
    runs = db.query(PipelineRun).order_by(PipelineRun.start_time.desc()).all()
    results = []
    for r in runs:
        tasks = db.query(PipelineTask).filter(PipelineTask.run_id == r.run_id).all()
        logs = db.query(PipelineLog).filter(PipelineLog.run_id == r.run_id).all()
        failed_tasks = [t.task_name for t in tasks if t.task_status == "FAILED"]
        skipped_tasks = [t.task_name for t in tasks if t.task_status == "SKIPPED"]
        rows_read_total = max((t.rows_read for t in tasks), default=r.source_count)
        rows_written_final = r.loaded_count
        missing_count = max(0, r.source_count - r.loaded_count - r.rejected_count)
        count_mismatch = (r.source_count != (r.loaded_count + r.rejected_count))

        results.append({
            "run_id": r.run_id,
            "pipeline_name": r.pipeline_name,
            "start_time": r.start_time,
            "end_time": r.end_time,
            "duration_seconds": round(r.duration_seconds, 2),
            "status": r.status,
            "source_count": r.source_count,
            "processed_count": r.processed_count,
            "rejected_count": r.rejected_count,
            "loaded_count": r.loaded_count,
            "missing_count": missing_count,
            "count_mismatch": count_mismatch,
            "rows_read_total": rows_read_total,
            "rows_written_final": rows_written_final,
            "failure_stage": r.failure_stage or (failed_tasks[0] if failed_tasks else None),
            "failed_tasks": failed_tasks,
            "skipped_tasks": skipped_tasks,
            "task_count": len(tasks),
            "error_log_count": sum(1 for l in logs if l.severity in ("ERROR", "CRITICAL")),
            "criticality": r.criticality,
            "watermark_ts": r.watermark_ts,
        })
    return results
