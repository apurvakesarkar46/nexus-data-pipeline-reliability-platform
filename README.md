# Anmol – Full-Stack & Recovery Engineer

## Module Package: `04_Anmol_Recovery_Frontend.zip`

### Responsibilities
Enterprise dark-navy React + Vite + Tailwind + Recharts dashboard (14 pages), Axios API layer, JWT protected routing, human approval gate UI, local reversible recovery simulator (6 allowlisted actions), and before-and-after verification engine.

### Contents Included
- Complete runnable source code assigned to Anmol
- Module tests and verification references
- Sample input/output files where applicable
- API & integration documentation
- Individual contribution report (`CONTRIBUTION_REPORT.md`)

### Quick Local Integration
1. Extract this package into the shared repository root `nexus-data-pipeline-reliability-platform/`.
2. Install Python dependencies: `pip install -r backend/requirements.txt`
3. Start backend: `uvicorn app.main:app --reload` (from `backend/`)
4. Run module tests: `pytest backend/tests/test_recovery.py -v`

### Windows PowerShell Git Commands
```powershell
git checkout -b feature/anmol-module
git status
git add frontend/ backend/app/modules/anmol_recovery_engine/
git commit -m "Anmol: Implement React incident dashboard, approval workflow, and recovery simulations"
git push -u origin feature/anmol-module
```
