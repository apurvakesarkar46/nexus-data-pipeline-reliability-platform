# NEXUS – AI-Powered Data Pipeline Reliability & Recovery Platform

<p align="center">
  <strong>Building Reliable, Observable, and Self-Recovering Data Pipelines</strong>
</p>

<p align="center">
  An intelligent data engineering platform designed to monitor pipeline health, detect data quality issues, identify incidents, analyze root causes, and support controlled recovery.
</p>

---

## Overview

**NEXUS** is an AI-powered data pipeline reliability and recovery platform developed to improve the reliability, observability, and resilience of modern data engineering workflows.

Data pipelines frequently encounter problems such as duplicate records, missing values, schema mismatches, failed ingestion jobs, delayed processing, and inconsistencies between related datasets. These issues can affect downstream analytics, reporting, and business decisions.

NEXUS addresses these challenges through an integrated platform that combines data ingestion, data quality validation, pipeline observability, incident detection, AI-assisted diagnosis, recovery planning, and verification.

The platform provides a centralized interface for monitoring pipeline activities, investigating incidents, understanding potential root causes, and managing recovery workflows with human approval.

## Key Objectives

- Build a reliable and observable data pipeline ecosystem.
- Automate data ingestion and validation workflows.
- Detect duplicate records and data quality violations.
- Identify and prioritize pipeline incidents.
- Use AI-assisted analysis to understand potential root causes.
- Generate structured recovery recommendations.
- Support controlled recovery through approval workflows.
- Verify recovery results and maintain audit records.

## Key Features

### 1. Data Ingestion and Engineering

- Upload and ingest structured datasets.
- Manage batch processing workflows.
- Validate incoming data against schema contracts.
- Support staging and ingestion operations.
- Track batch execution and processing information.
- Maintain dataset and pipeline configuration.

### 2. Pipeline Observability

- Monitor pipeline execution and operational metrics.
- Detect data quality issues.
- Identify duplicate records.
- Perform reconciliation checks.
- Track pipeline incidents and their severity.
- Provide visibility into data reliability.

### 3. Incident Management

- Detect pipeline and data-related incidents.
- Categorize incidents based on their nature.
- Prioritize incidents using severity and impact information.
- Search and filter incidents.
- View incident details and supporting evidence.
- Trigger incident detection workflows.

### 4. AI-Assisted Diagnosis

- Analyze pipeline failures and data anomalies.
- Identify potential root causes.
- Generate structured diagnostic information.
- Prepare recovery recommendations.
- Validate AI-generated responses.
- Provide fallback handling when AI services are unavailable.

### 5. Recovery Planning and Execution

- Generate recovery plans for detected incidents.
- Recommend corrective actions.
- Support human approval before recovery execution.
- Simulate recovery operations.
- Execute approved recovery workflows.
- Verify recovery results.

### 6. Audit and Verification

- Maintain records of recovery-related activities.
- Track approval and execution information.
- Verify the outcome of recovery operations.
- Improve traceability and operational accountability.

---

## System Architecture

NEXUS follows a modular full-stack architecture.

```text
                 NEXUS PLATFORM
                       |
          +------------+------------+
          |                         |
     FRONTEND                    BACKEND
    React + Vite                 FastAPI
          |                         |
          |                  +------+------+
          |                  |             |
          |              REST APIs     Authentication
          |                  |             |
          |          +-------+-------------+
          |          |
          |     DATA ENGINEERING
          |          |
          |     Data Ingestion
          |     Batch Processing
          |     Schema Validation
          |     Staging Management
          |          |
          |     OBSERVABILITY
          |          |
          |     Quality Checks
          |     Duplicate Detection
          |     Reconciliation
          |     Incident Detection
          |          |
          |     AI DIAGNOSIS
          |          |
          |     Root Cause Analysis
          |     Recovery Planning
          |     Response Validation
          |          |
          |     RECOVERY ENGINE
          |          |
          |     Approval Workflow
          |     Recovery Simulation
          |     Verification
          |     Audit Logging
          |          |
          +----------+-------------+
                     |
                  DATABASE
                     |
              Data and Results
```

## Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React.js, JavaScript, Vite |
| UI Components | Lucide React, Recharts |
| API Communication | Axios, REST APIs |
| Backend | Python, FastAPI |
| API Server | Uvicorn |
| Data Processing | Pandas, NumPy |
| Data Visualization | Matplotlib, Recharts |
| Database | SQLAlchemy-supported database |
| Authentication | JWT, Python-JOSE |
| Validation | Schema Contracts, Data Quality Checks |
| Testing | Pytest, HTTPX |
| Version Control | Git, GitHub |

---

## Project Modules and Team Contributions

NEXUS is organized into specialized modules to support modular development and integration.

### 1. Apurva – Data Engineering

**Module:** `apurva_data_engineering`

Responsibilities:
- Data ingestion and batch management.
- Dataset generation and processing.
- Schema contract management.
- Data validation.
- Staging operations.
- Ingestion API integration.

Key components:
- `batch_manager.py`
- `data_generator.py`
- `ingestion_engine.py`
- `ingestion_routes.py`
- `schema_validator.py`
- `staging_manager.py`
- `pipeline_config.json`
- `schema_contract.json`

### 2. Srawan – Pipeline Observability

**Module:** `srawan_observability`

Responsibilities:
- Pipeline monitoring and observability.
- Data quality analysis.
- Duplicate detection.
- Incident identification.
- Severity assessment.
- Data reconciliation.

Key components:
- `duplicate_detector.py`
- `incident_detector.py`
- `incident_routes.py`
- `observability_engine.py`
- `quality_engine.py`
- `reconciliation_engine.py`
- `severity_engine.py`

### 3. Zaid – AI Diagnosis and Recovery Planning

**Module:** `zaid_ai_recovery`

Responsibilities:
- AI-assisted incident diagnosis.
- Root cause analysis.
- Recovery planning.
- Prompt management.
- Response validation.
- Fallback handling.

Key components:
- `ai_service.py`
- `diagnosis_routes.py`
- `fallback_engine.py`
- `prompt_templates.py`
- `recovery_planner.py`
- `response_validator.py`
- `root_cause_analyzer.py`

### 4. Anmol – Recovery Engine

**Module:** `anmol_recovery_engine`

Responsibilities:
- Recovery simulation.
- Approved recovery execution.
- Recovery verification.
- Validation of recovery outcomes.

Key components:
- `recovery_simulator.py`
- `verification_engine.py`

### 5. Adarsh – QA and Audit

**Module:** `adarsh_qa_audit`

Responsibilities:
- Quality assurance support.
- Recovery activity audit logging.
- Operational traceability.
- Audit event recording.

---

## Project Structure

```text
NEXUS_COMPLETE_PROJECT/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── auth.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   │
│   │   ├── routes/
│   │   │   ├── dashboard_routes.py
│   │   │   └── recovery_routes.py
│   │   │
│   │   └── modules/
│   │       ├── apurva_data_engineering/
│   │       ├── srawan_observability/
│   │       ├── zaid_ai_recovery/
│   │       ├── anmol_recovery_engine/
│   │       └── adarsh_qa_audit/
│   │
│   ├── tests/
│   ├── requirements.txt
│   └── venv/
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.js
│   └── index.html
│
├── data/
│   ├── raw/
│   └── recovery/
│
├── reports/
│
├── .gitignore
└── README.md
```

*Note: The directory structure above describes the main project organization. Additional files and folders may be present in the complete project.*

---

## Installation and Setup

### Prerequisites

Install the following before running the project:

- Python 3.11 or later
- Node.js and npm
- Git
- Visual Studio Code (recommended)

### 1. Clone the Repository

```bash
git clone https://github.com/apurvakesarkar46/nexus-data-pipeline-reliability-platform.git
```

Navigate into the project:

```bash
cd nexus-data-pipeline-reliability-platform
```

### 2. Backend Setup

Open a terminal and navigate to the backend directory:

```powershell
cd backend
```

Create a Python virtual environment:

```powershell
py -3.11 -m venv venv
```

Activate the virtual environment:

```powershell
.\venv\Scripts\Activate.ps1
```

Install the required Python dependencies:

```powershell
py -3.11 -m pip install -r requirements.txt
```

### 3. Start the Backend Server

Run:

```powershell
py -3.11 -m uvicorn app.main:app --reload --port 8000
```

The backend will be available at:

- Backend URL: http://127.0.0.1:8000
- API Documentation: http://127.0.0.1:8000/docs
- Alternative API Documentation: http://127.0.0.1:8000/redoc

Keep this terminal running.

### 4. Frontend Setup

Open a second terminal.

Navigate to the frontend directory:

```powershell
cd frontend
```

Install frontend dependencies:

```powershell
npm install
```

Start the Vite development server:

```powershell
npm run dev
```

The frontend will be available at:

**http://localhost:5173/**

Keep this terminal running as well.

---

## Running the Complete Application

Two terminals are required to run the complete application locally.

| Component | Command | Local URL |
|---|---|---|
| Backend | `py -3.11 -m uvicorn app.main:app --reload --port 8000` | http://localhost:8000 |
| Frontend | `npm run dev` | http://localhost:5173 |
| API Documentation | FastAPI Swagger | http://localhost:8000/docs |

**Important:** Start the backend before testing frontend operations that require API communication.

---

## API Modules

The backend exposes REST API endpoints for different platform capabilities.

| API Module | Endpoint | Purpose |
|---|---|---|
| Authentication | `/api/auth/login` | User authentication |
| Dashboard | `/api/dashboard` | Dashboard information |
| Ingestion | `/api/ingestion` | Data ingestion operations |
| Incidents | `/api/incidents` | Incident management |
| Recovery | `/api/recovery` | Recovery planning and execution |

Additional endpoints are documented through the FastAPI Swagger interface.

Explore the API documentation:

http://localhost:8000/docs

---

## Testing

NEXUS includes a backend test suite using Pytest.

Navigate to the backend directory and activate the virtual environment.

Run all tests:

```powershell
py -3.11 -m pytest tests/ -v
```

Run an individual test module:

```powershell
py -3.11 -m pytest tests/test_ingestion.py -v
```

Other test modules include:

- `test_ai_fallback.py`
- `test_incidents.py`
- `test_reconciliation.py`
- `test_recovery.py`

---

## Workflow

The NEXUS platform follows an integrated data reliability workflow:

1. **Data Ingestion:** Upload and ingest incoming datasets.
2. **Batch Processing:** Process records through the ingestion pipeline.
3. **Schema Validation:** Validate incoming data against defined schema contracts.
4. **Data Quality Assessment:** Identify missing, duplicate, and inconsistent records.
5. **Observability:** Monitor pipeline execution and data reliability.
6. **Incident Detection:** Identify and prioritize detected issues.
7. **AI Diagnosis:** Analyze incidents and determine potential root causes.
8. **Recovery Planning:** Generate structured recovery recommendations.
9. **Human Approval:** Review and approve recovery actions.
10. **Recovery Execution:** Simulate or execute approved recovery operations.
11. **Verification:** Validate the recovery outcome.
12. **Audit Logging:** Maintain records of relevant operational activities.

---

## Security and Reliability Considerations

- JWT-based authentication for protected API operations.
- Schema validation to improve data consistency.
- Controlled recovery workflows with approval steps.
- Recovery verification to assess execution outcomes.
- Audit logging for traceability.
- Fallback handling for AI service availability.
- Environment-based configuration for deployment settings.

Production deployments should use secure environment variables, strong authentication secrets, HTTPS, restricted database access, and appropriate backup procedures.

---

## Future Enhancements

- Real-time pipeline monitoring and alerting.
- Integration with cloud-based data platforms.
- Support for Apache Airflow and distributed orchestration.
- Advanced anomaly detection using machine learning.
- Automated recovery recommendations based on historical incidents.
- Expanded observability dashboards.
- Role-based access control.
- Integration with enterprise notification systems.
- Enhanced monitoring of pipeline performance and SLA compliance.

---

## Learning Outcomes

Through the development of NEXUS, the project brings together practical concepts from:

- Data Engineering and ETL Pipelines.
- Python Backend Development.
- REST API Design and Integration.
- Data Quality and Schema Validation.
- Data Observability and Reconciliation.
- Artificial Intelligence and Root Cause Analysis.
- Automated Recovery Workflows.
- Database Management.
- Full-Stack Application Development.
- Software Testing and Version Control.

---

## Contributors

NEXUS is developed through collaborative contributions across specialized engineering modules.

| Contributor | Area of Responsibility |
|---|---|
| Apurva Kesarkar | Data Engineering and Ingestion |
| Srawan | Pipeline Observability |
| Zaid | AI Diagnosis and Recovery Planning |
| Anmol | Recovery Engine |
| Adarsh | QA and Audit |

---

## Repository

**GitHub:** [NEXUS – AI-Powered Data Pipeline Reliability & Recovery Platform](https://github.com/apurvakesarkar46/nexus-data-pipeline-reliability-platform)

---

## License

This project is developed for educational, collaborative, and demonstration purposes.

A formal open-source license can be added to the repository if the project is intended for public distribution.

---

<p align="center">
  <strong>NEXUS</strong><br/>
  Making Data Pipelines More Reliable, Observable, and Resilient.
</p>
