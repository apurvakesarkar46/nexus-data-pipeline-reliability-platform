# Individual Contribution Report – Apurva (Data Engineering Lead)

| Field | Value |
|---|---|
| **Date** | 2026-12-26 |
| **Team Name** | NEXUS Reliability Team |
| **Student Name** | Apurva |
| **HCL ID** | `[To Be Filled by Student]` |
| **College ID** | `[To Be Filled by Student]` |
| **Hackathon Topic** | Day 06 – AI-Powered Autonomous Data Pipeline Recovery & Reliability Platform |
| **Role** | Data Engineering Lead |
| **ZIP Archive** | `deliverables/01_Apurva_Data_Engineering.zip` |
| **Git Commit** | `Apurva: Implement data ingestion, synthetic datasets, staging, and schema contracts` |

## Task Assigned
Build synthetic retail datasets, CSV/JSON ingestion engine, batch registry with idempotency, source-to-staging normalization, schema contracts with drift detection, database integration, ingestion APIs, and integrate all five modules into one runnable FastAPI platform.

## Work Completed
- `data_generator.py`: Deterministic (`seed=42`) generator producing 552 orders, 480 payments, 200 inventory snapshots, 12 pipeline runs, task telemetry, logs, DQ results, and 6 reproducible scenario packs (`INC-01`..`INC-06`).
- `ingestion_engine.py`: CSV/JSON parser with clear validation errors, pre-processing validation, lineage tracking, and SQLAlchemy persistence.
- `batch_manager.py`: Unique batch IDs, SHA-256 checksums, idempotency registry (**A1**), and watermark tracking (**A3**).
- `staging_manager.py`: Immutable raw-file preservation (`data/raw/` never mutated) and normalized staging writes (`data/staging/`).
- `schema_validator.py` & `schema_contract.json`: Contract validation and drift detection (**A7**) catching added, removed, renamed, and type-changed fields.
- `pipeline_config.json`: Thresholds, retry limits, watermark settings, DAG dependencies, and safety allowlist.
- `ingestion_routes.py`: Protected REST endpoints (`/api/ingestion/*`).

## Technical Implementation
Python 3.12, FastAPI, SQLAlchemy (SQLite default + PostgreSQL via `DATABASE_URL`), Pandas, JSON schema contracts, SHA-256 idempotency.

## Challenges Faced & Resolution
- **Challenge:** Normal ingestion must reject duplicate retry replays (TEST-01), while the seeded demo DB still needs the 18 duplicate orders from `INC-02` visible for demonstration.
- **Resolution:** Parameterized `enforce_idempotency` and `persist_orders_allow_duplicates` explicitly in `ingest_file()` so production/API replay paths stay strictly idempotent while initial demo seeding showcases `INC-02`.

## What I Learned Today
Designing immutable raw-to-staging data architectures with SHA-256 lineage tracking, versioned schema contracts, and idempotent control tables.

## Submission Links
- **GitHub Repository:** https://github.com/apurvakesarkar46/nexus-data-pipeline-reliability-platform
- **Module Folder:** `backend/app/modules/apurva_data_engineering/`
- **Project Report:** `docs/FINAL_PROJECT_REPORT.md`
- **Demo Video:** `deliverables/NEXUS_Demo_Video.mp4` (upload link pending)
- **Architecture Diagram:** `docs/architecture_diagram.png`
- **Output Screenshots:** `docs/screenshots/`
- **Testing Report:** `reports/test_report.html`
- **Submission Time:** `[To Be Filled on Submission]`
