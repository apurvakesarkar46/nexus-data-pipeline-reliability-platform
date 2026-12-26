# API & Integration Contract – Anmol

## Assigned Endpoints
- POST /api/recovery/approve
- POST /api/recovery/reject
- POST /api/recovery/simulate
- GET /api/recovery/history
- GET /api/dashboard/summary
- GET /api/dashboard/metrics
- GET /api/dashboard/trends

## Shared Platform Dependencies
- Database: SQLAlchemy ORM (`backend/app/models.py`)
- Auth: JWT Bearer token (`backend/app/auth.py`)
- Config: Environment-driven (`backend/app/config.py`)
