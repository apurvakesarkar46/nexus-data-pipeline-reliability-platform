# Apurva – Data Engineering Lead

## Module Package: `01_Apurva_Data_Engineering.zip`

### Responsibilities
Synthetic dataset generation (552 orders, 480 payments, 200 inventory), CSV/JSON ingestion, batch registry (A1), staging normalization, schema contract & drift detection (A7), and ingestion APIs.

### Contents Included
- Complete runnable source code assigned to Apurva
- Module tests and verification references
- Sample input/output files where applicable
- API & integration documentation
- Individual contribution report (`CONTRIBUTION_REPORT.md`)

### Quick Local Integration
1. Extract this package into the shared repository root `nexus-data-pipeline-reliability-platform/`.
2. Install Python dependencies: `pip install -r backend/requirements.txt`
3. Start backend: `uvicorn app.main:app --reload` (from `backend/`)
4. Run module tests: `pytest backend/tests/test_ingestion.py -v`

### Windows PowerShell Git Commands
```powershell
git checkout -b feature/apurva-module
git status
git add backend/app/modules/apurva_data_engineering/ data/raw/
git commit -m "Apurva: Implement data ingestion, synthetic datasets, staging, and schema contracts"
git push -u origin feature/apurva-module
```
