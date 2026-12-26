# API & Integration Contract – Apurva

## Assigned Endpoints
- POST /api/ingestion/upload
- POST /api/ingestion/process
- GET /api/ingestion/batches
- GET /api/ingestion/batches/{batch_id}
- GET /api/ingestion/schema-contract
- POST /api/ingestion/validate-schema

## Shared Platform Dependencies
- Database: SQLAlchemy ORM (`backend/app/models.py`)
- Auth: JWT Bearer token (`backend/app/auth.py`)
- Config: Environment-driven (`backend/app/config.py`)
