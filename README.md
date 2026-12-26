
# NEXUS – AI-Powered Data Pipeline Reliability & Recovery Platform

[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React-61DAFB)](https://react.dev/)
[![Database](https://img.shields.io/badge/Database-SQLite%20%7C%20PostgreSQL-blue)](https://www.postgresql.org/)
[![Testing](https://img.shields.io/badge/Tests-25%2F25%20Passed-success)](#testing)
[![License](https://img.shields.io/badge/License-MIT-green)](#license)

---

## 1. Project Overview

**NEXUS** is an AI-powered, full-stack data pipeline reliability and recovery platform designed for NorthStar Retail Analytics.

It monitors retail data pipelines, detects operational incidents, identifies potential root causes, calculates business impact, and provides safe recovery recommendations through a human-approved workflow.

The platform combines deterministic Python/SQL processing, evidence-grounded AI diagnosis, reversible recovery simulations, and automated verification to improve data reliability and operational transparency.

## 2. Problem Statement

Retail analytics pipelines process data from multiple sources, including orders, payments, inventory, and delivery systems.

Failures such as partial data loads, duplicate records, payment mismatches, schema changes, late-arriving data, and data-quality violations can result in inaccurate business reports and unreliable dashboards.

Traditional monitoring systems often report errors without explaining their business impact or providing safe recovery procedures.

NEXUS addresses these challenges through automated incident detection, evidence-based diagnosis, controlled recovery, and post-recovery verification.

## 3. Key Features

- **Pipeline Monitoring:** Tracks pipeline runs, tasks, logs, and dependencies.
- **Incident Detection:** Identifies six mandatory incident categories using deterministic rules.
- **Business Impact Analysis:** Calculates affected records, quality failures, and payment discrepancies.
- **Incident Prioritization:** Uses a normalized severity and priority scoring formula.
- **AI Root-Cause Analysis:** Generates structured, evidence-grounded incident explanations.
- **Deterministic Fallback:** Continues diagnosis when external AI services are unavailable.
- **Human Approval Workflow:** Requires explicit approval before state-changing recovery operations.
- **Recovery Simulation:** Executes allowlisted, local, reversible recovery operations.
- **Post-Recovery Verification:** Compares results before and after recovery.
- **Audit Trail:** Maintains records of approvals, recovery executions, and verification results.
- **Interactive Dashboard:** Provides operational insights through a React-based console.
- **Automated Testing:** Includes 25 automated tests and acceptance reports.

## 4. System Architecture

```text
              DATA SOURCES (CSV / JSON)
                         |
                         v
             INPUT INGESTION & NORMALIZATION
                         |
                         v
              SCHEMA CONTRACT & DRIFT CHECK
                         |
                         v
               IMMUTABLE RAW DATA ARCHIVE
                         |
                         v
             STAGING DB & IDEMPOTENCY REGISTRY
                         |
                         v
             PIPELINE OBSERVABILITY & DAG ENGINE
                         |
                         v
             DETERMINISTIC INCIDENT DETECTION
                         |
                         v
                SEVERITY & PRIORITY SCORING
                         |
                         v
                  AI ROOT-CAUSE ANALYSIS
                         |
                         v
                ALLOWLISTED RECOVERY PLANNER
                         |
                         v
                  HUMAN APPROVAL GATE
                         |
                         v
              LOCAL RECOVERY SIMULATION
                         |
                         v
                POST-RECOVERY VERIFICATION
                         |
                         v
                 AUDIT TRAIL & DASHBOARD
```

**Architecture files:**
- Mermaid source: `docs/architecture.mmd`
- Architecture diagram: `docs/architecture_diagram.png`

## 5. Six Incident Scenarios

NEXUS detects six mandatory pipeline incident categories.

| Incident | Category | Severity | Priority |
|---|---|---|---:|
| INC-01 | Partial Pipeline Load | Critical | 97.50 |
| INC-02 | Duplicate Batch After Retry | High | 54.79 |
| INC-03 | Payment Reconciliation Mismatch | Critical | 83.50 |
| INC-04 | Schema Drift | Critical | 95.50 |
| INC-05 | Late-Arriving Data | High | 41.23 |
| INC-06 | Data-Quality Threshold Breach | High | 59.85 |

### Key Detection Evidence

- **INC-01:** 500 records read, 320 loaded, 180 missing.
- **INC-02:** 18 duplicate order records.
- **INC-03:** 28 missing, 12 failed, 20 mismatched, and 8 duplicate payments; $20,777.35 variance.
- **INC-04:** Detects column renaming, removed columns, added columns, and data-type changes.
- **INC-05:** Identifies 12 records arriving before the configured watermark.
- **INC-06:** Detects 22 invalid rows, exceeding the 3.0% quality threshold.

## 6. Advanced Technical Requirements

| Requirement | Implementation |
|---|---|
| A1 | SHA-256 batch tracking and idempotency registry |
| A2 | DAG dependency analysis and downstream blocking |
| A3 | Deterministic incident evidence and business impact computation |
| A4 | Structured AI diagnosis with validated JSON output |
| A5 | Human approval gate for recovery execution |
| A6 | Normalized incident priority scoring |
| A7 | Schema contracts and schema drift detection |
| A8 | Post-recovery verification and effectiveness scorecard |

### Priority Formula

```text
Priority Score =
0.35 × S_norm +
0.25 × R_norm +
0.25 × I_norm +
0.15 × C_norm
```

The score is normalized between 0 and 100, with deterministic tie-breaking.

## 7. AI Diagnosis & Recovery Safety

NEXUS separates AI reasoning from deterministic computation and recovery execution.

- AI uses verified incident evidence for root-cause explanations.
- Numeric counts and financial impact are calculated by Python/SQL.
- Structured JSON output is validated against the A4 contract.
- Invalid or unavailable AI responses trigger deterministic fallback mode.
- Missing evidence results in a **Needs Investigation** status.
- Dangerous SQL and shell patterns are blocked.
- AI cannot directly execute SQL, shell commands, or recovery operations.
- Unapproved or rejected recovery actions return HTTP 403.
- Original files under `data/raw/` remain unchanged.
- Recovery outputs are isolated under `data/recovery/`.

## 8. Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2 |
| Database | SQLite, PostgreSQL, SQLAlchemy |
| Data Processing | Pandas, NumPy, Python, SQL |
| Frontend | React 18, Vite 6, Tailwind CSS |
| Visualization | Recharts, Lucide Icons |
| API Integration | Axios, REST APIs |
| AI Integration | OpenAI-compatible LLM client, deterministic fallback |
| Security | JWT, bcrypt, RBAC, CORS |
| Testing | Pytest, FastAPI TestClient |
| Deployment | Docker, Docker Compose, Nginx, Render |

## 9. Synthetic Dataset

The project uses reproducible synthetic retail datasets generated with `seed=42`.

| Dataset | Records |
|---|---:|
| Orders | 552 |
| Payments | 480 |
| Inventory | 200 |
| Pipeline Runs | 12 |

Additional datasets include:

- `pipeline_tasks.csv`
- `pipeline_logs.csv`
- `data_quality_results.csv`
- `pipeline_config.json`
- Reproducible incident scenarios and detection manifests.

## 10. Recovery Workflow

```text
Incident Selection
        |
Evidence Inspection
        |
Recovery Plan Generation
        |
Precondition Validation
        |
Human Approval
        |
Local Recovery Simulation
        |
Before/After Verification
        |
Immutable Audit Record
```

Recovery operations use an allowlist and isolated output directories. Original source data is preserved throughout the process.

## 11. Database Design

NEXUS uses a relational database containing 19 related tables:

`users`, `pipeline_batches`, `pipeline_runs`, `pipeline_tasks`, `pipeline_logs`, `orders`, `payments`, `inventory`, `data_quality_results`, `schema_contracts`, `incidents`, `incident_evidence`, `ai_diagnoses`, `recovery_plans`, `recovery_actions`, `approval_records`, `recovery_executions`, `verification_results`, and `audit_logs`.

SQLite is the default local database. PostgreSQL can be configured through `DATABASE_URL`.

## 12. Project Structure

```text
nexus-data-pipeline-reliability-platform/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── auth.py
│   │   ├── seed.py
│   │   ├── routes/
│   │   └── modules/
│   │       ├── apurva_data_engineering/
│   │       ├── srawan_observability/
│   │       ├── zaid_ai_recovery/
│   │       ├── anmol_recovery_engine/
│   │       └── adarsh_qa_audit/
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
├── data/
│   ├── raw/
│   ├── scenarios/
│   ├── staging/
│   └── recovery/
│
├── docs/
│   ├── architecture.mmd
│   ├── architecture_diagram.png
│   ├── API_DOCUMENTATION.md
│   ├── DEPLOYMENT_GUIDE.md
│   └── FINAL_PROJECT_REPORT.md
│
├── reports/
├── deliverables/
├── scripts/
├── docker-compose.yml
├── .env.example
└── README.md
```

## 13. Installation & Local Setup

### Prerequisites

- Python 3.12
- Node.js and npm
- Git
- VS Code (recommended)

### Step 1: Clone the Repository

```powershell
git clone https://github.com/apurvakesarkar46/nexus-data-pipeline-reliability-platform.git
cd nexus-data-pipeline-reliability-platform
```

### Step 2: Configure the Backend

```powershell
Copy-Item .env.example .env

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r backend\requirements.txt

$env:PYTHONPATH="backend"

python -m app.seed
```

### Step 3: Start the Backend

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend: `http://127.0.0.1:8000`

Swagger API Documentation: `http://127.0.0.1:8000/docs`

### Step 4: Start the Frontend

Open a second terminal:

```powershell
cd frontend

npm install
npm run dev
```

Frontend: `http://localhost:5173`

## 14. Environment Configuration

Configure application settings in `.env` using `.env.example` as the template.

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Database connection |
| `AI_ENABLED` | Enables or disables external AI diagnosis |
| `AI_API_KEY` | Optional AI service credential |

When AI is disabled or credentials are unavailable, the application uses its clearly labelled deterministic fallback mode.

**Security:** Never commit `.env` files, passwords, tokens, or real API keys.

## 15. Testing

Run the automated test and report-generation process:

```powershell
$env:PYTHONPATH="backend"

python backend\app\modules\adarsh_qa_audit\report_generator.py
```

### Latest Verified Results

| Metric | Result |
|---|---:|
| Automated Tests | 25 |
| Passed | 25 |
| Failed | 0 |
| Pass Rate | 100% |
| Mandatory Acceptance Tests | 8/8 |

Generated reports:

- `reports/test_report.html`
- `reports/test_report.json`
- `reports/test_report.md`
- `reports/acceptance_results.json`

## 16. Team Contributions

| Member | Role | Main Responsibility |
|---|---|---|
| Apurva | Data Engineering Lead | Data ingestion, synthetic datasets, staging, idempotency, and schema contracts |
| Srawan | Data Reliability Engineer | Pipeline observability, DAG analysis, incident detection, severity, and reconciliation |
| Zaid | AI Engineer | AI diagnosis, structured JSON validation, deterministic fallback, and recovery planning |
| Anmol | Full-Stack & Recovery Engineer | React dashboard, approval workflow, and recovery simulations |
| Adarsh | QA Automation & Platform Engineer | Automated testing, audit trail, verification, and effectiveness scorecard |

## 17. Documentation & Deliverables

| Resource | Location |
|---|---|
| Final Project Report | `docs/FINAL_PROJECT_REPORT.md` |
| API Documentation | `docs/API_DOCUMENTATION.md` |
| Architecture Source | `docs/architecture.mmd` |
| Architecture Diagram | `docs/architecture_diagram.png` |
| Deployment Guide | `docs/DEPLOYMENT_GUIDE.md` |
| Test Reports | `reports/` |
| Screenshots | `docs/screenshots/` |
| Demo Video | `deliverables/NEXUS_Demo_Video.mp4` |
| Team Work Tracker | `deliverables/NEXUS_Team_Work_Tracker.xlsx` |

**Demo Video Link:** [Add YouTube or Google Drive link here]

## 18. Future Enhancements

- Apache Airflow or Prefect integration for production orchestration.
- Slack and PagerDuty incident notifications.
- PostgreSQL-based incident history and analytics.
- Vector-based incident memory for contextual diagnosis.
- Automated schema-contract validation and pull requests.
- Integration with real enterprise retail data sources.

## 19. License

This project is licensed under the **MIT License**.

Developed as an academic hackathon demonstration project for NorthStar Retail Analytics – Model Hackathon, Day 06.

---

**NEXUS – Making Data Pipelines Reliable, Explainable, and Recoverable.**
