# CloudGuard – Intelligent Cloud Security Management System

[![Version](https://img.shields.io/badge/version-1.0.0-0f172a?style=flat-square)](reports/CLOUDGUARD_P10_CLEANUP_IMPLEMENTATION_REPORT.md)
[![Mode](https://img.shields.io/badge/mode-LOCAL__SIMULATION-0891b2?style=flat-square)](#simulation-scope)
[![Tests](https://img.shields.io/badge/backend%20tests-57%2F57%20passing-1d4ed8?style=flat-square)](architecture/TECHNICAL_REFERENCE.md#testing--reproducible-verification-commands)
[![Stack](https://img.shields.io/badge/stack-React%20%7C%20FastAPI%20%7C%20SQLite-1e293b?style=flat-square)](#technology-stack--main-modules)

**CloudGuard** is a full-stack Cloud Security Posture Management (CSPM) web application built with **React, TypeScript, Three.js, Python FastAPI, SQLAlchemy, and SQLite**. It evaluates persisted cloud resource JSON configurations across 15 deterministic security rules, scores risk contextually, maps partial compliance controls, guides administrator-approved remediation workflows, and provides unified security monitoring and hardened JWT authentication.

<a id="simulation-scope"></a>
> [!IMPORTANT]
> **LOCAL_SIMULATION Scope:** CloudGuard operates strictly locally (`CLOUD_CONNECTION_STATUS=NOT_CONFIGURED`) using SQLite (`backend/cloudguard.db`). It **does not** scan live AWS/Azure/GCP accounts, remediate real infrastructure, issue official compliance certification, or use trained ML risk models.

<p align="center">
  <img src="screenshots/cloudguard-welcome.png" alt="CloudGuard Welcome Page with 3D Infrastructure Visualization" width="840" />
</p>

---

## Key Features

- **15-Rule Assessment Engine & Config Editor:** Evaluates simulated S3, IAM, EC2, and Security Group JSON configurations, tracks `DETECTED`/`RE_DETECTED`/`RESOLVED` history, and auto-resolves fixed S3 findings on re-scan.
- **Contextual Risk Scoring (`0–10` / `0–100` / `0–100%`):** Assigns `P1–P4` priorities using rule base scores plus environment criticality, direct public exposure, and IAM/credential blast radius while keeping `ENGINE` results separate from `SEEDED` demo records.
- **Compliance & Guided Remediation:** Maps rule checks (`PASS`/`FAIL`/`NOT_ASSESSED`) across partial simulated subsets of **CIS AWS**, **AWS FSBP**, and **NIST CSF**; provides step-by-step fix guidance with `409` duplicate/resolved guards.
- **Observability & Hardened Auth:** Unifies monitoring telemetry, dynamic alerts, and redacted audit logs (`Unauthenticated Client` attribution) behind PBKDF2 hashing, HS256 JWTs with `jti` logout revocation, `429` throttling, `413` body limits, and Light/Dark themes.

---

## Application Screenshots

| Welcome (3D Scene) | Security Dashboard | Cloud Resources |
| :---: | :---: | :---: |
| ![Welcome](screenshots/cloudguard-welcome.png) | ![Dashboard](screenshots/security-dashboard.png) | ![Resources](screenshots/cloud-resources.png) |
| **Security Findings** | **Assessment & Scan Modal** | **Remediation Centre** |
| ![Findings](screenshots/security-findings.png) | ![Assessment Engine](screenshots/assessment-engine.png) | ![Remediation](screenshots/remediation-centre.png) |
| **Compliance Overview** | **Security Monitoring** | **Audit Logs** |
| ![Compliance](screenshots/compliance-dashboard.png) | ![Monitoring](screenshots/security-monitoring.png) | ![Audit Logs](screenshots/audit-logs.png) |
| **Reports & Exports** | **Settings (Dark Theme)** | **Technical Reference** |
| ![Reports](screenshots/reports-dashboard.png) | ![Settings](screenshots/settings-themes.png) | See [architecture/TECHNICAL_REFERENCE.md](architecture/TECHNICAL_REFERENCE.md) for all APIs, rules, & verification commands. |

---

## Technology Stack & Main Modules

| Layer | Technologies | Core Application Modules (13 Logical Modules) |
| :--- | :--- | :--- |
| **Frontend & 3D** | React 18, TypeScript, Vite 6, Tailwind CSS, Recharts, Three.js / R3F | `Welcome (3D)`, `Login`, `Dashboard`, `Cloud Resources`, `Security Findings`, `Scan History & Engine` |
| **Backend & Auth** | Python 3.12, FastAPI, Pydantic v2, PyJWT (`HS256` + `jti` revocation) | `Security Monitoring`, `Compliance`, `Remediation Centre`, `Reports (CSV/PDF)`, `Audit Logs`, `Settings` |
| **Persistence** | SQLite (`cloudguard.db`), SQLAlchemy 2.0, Alembic (4 revisions) | Normalized 10-table schema with `ENGINE` vs `SEEDED` separation & redacted audit logs |

---

## Architecture Overview

```mermaid
flowchart LR
    UI["React + TypeScript SPA<br/>Vite (:5180) · 3D & Recharts"] -->|"Bearer JWT"| MW["FastAPI Middleware<br/>SecurityHeaders · CORS · 16KB Limit"]
    MW --> API["31 Authenticated Endpoints<br/>HS256 + JTI Revocation + 429 Limiter"]
    API --> SVC["Domain Services<br/>Assessment · Risk · Compliance · Remediation · Audit"]
    SVC --> DB[("SQLite + Alembic<br/>cloudguard.db · 10 Tables")]
    style UI fill:#0f172a,stroke:#38bdf8,color:#f8fafc
    style MW fill:#1e293b,stroke:#2563eb,color:#f8fafc
    style API fill:#1e293b,stroke:#2563eb,color:#f8fafc
    style SVC fill:#0f172a,stroke:#06b6d4,color:#f8fafc
    style DB fill:#082f49,stroke:#38bdf8,color:#f8fafc
```

---

## Repository Structure

```text
CloudGuard/
├── backend/          # FastAPI backend, 15 rules, Alembic migrations, seed.py, 57 unittest cases
├── frontend/         # React 18 + TypeScript SPA, Vite config (:5180), Recharts, Three.js hero
├── architecture/     # Technical Reference (TECHNICAL_REFERENCE.md), system architecture & UI/3D docs
├── reports/          # 17 chronological engineering implementation reports (P1–P10)
├── testing/          # 5 security audit & final regression test reports (including P9 audit)
├── screenshots/      # 11 application screenshots rendered from live CloudGuard v1.0
├── .gitignore        # Excludes .env*, *.db, .venv, node_modules, frontend/dist
└── README.md         # Project homepage, beginner setup guide, & documentation navigation
```

---

## Installation & Startup Guide (Windows PowerShell)

CloudGuard runs as **two separate local processes** (Backend API on port `8000` and Frontend UI on port `5180`) in **two separate Windows PowerShell terminals**.

### A. Prerequisites

Before starting, ensure you have **Python 3.12**, **Node.js & npm**, **Git**, **VS Code** (or another editor), and **Windows PowerShell** installed. Verify each tool in PowerShell:

```powershell
python --version   # Confirms Python 3.12+ is installed and available on PATH
node --version     # Confirms Node.js runtime is installed (verified on v22.13.0)
npm --version      # Confirms npm package manager is available for frontend packages
git --version      # Confirms Git CLI is installed for cloning/managing the repository
```

### B. Backend Installation (Terminal 1 – FastAPI + SQLite)

Open your **first PowerShell terminal** (keep this terminal open while using CloudGuard). If you haven't cloned the repo yet, run `git clone https://github.com/bairegowda1003/CloudGuard-Intelligent-Cloud-Security-Management-System.git`.

```powershell
# 1. Navigate into the backend directory
cd "C:\Users\BAIRE GOWDA\Downloads\CLOUDGUARD\backend"

# 2. Create a Python virtual environment only if .venv does not already exist
if (!(Test-Path .venv)) { python -m venv .venv }

# 3. Activate the virtual environment for this terminal session
.\.venv\Scripts\Activate.ps1

# 4. Install pinned backend dependencies from backend/requirements.txt
python -m pip install -r requirements.txt

# 5. Optional environment file setup (only needed if you want persistent JWT secrets across restarts)
#    If omitted, CloudGuard auto-generates a secure ephemeral per-process secret in memory.
#    If you run: Copy-Item .env.example .env
#    You MUST replace JWT_SECRET_KEY=replace-with-... inside backend/.env with a >=32-char secret:
#    python -c "import secrets; print(secrets.token_urlsafe(48))"

# 6. Apply Alembic schema migrations to cloudguard.db (safe to run; leaves existing data intact)
alembic upgrade head

# 7. INITIAL DATABASE SETUP ONLY: populate baseline simulation data on a new/empty database
#    Skip this if backend/cloudguard.db already contains your working/assessed records.
python seed.py

# 8. Start the FastAPI server and keep this terminal running
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- **Backend API URL:** `http://127.0.0.1:8000`
- **Health Endpoint:** `http://127.0.0.1:8000/api/health`
- **Swagger API Docs (when `ENABLE_API_DOCS=true`):** `http://127.0.0.1:8000/api/docs`

### C. Frontend Installation (Terminal 2 – React + Vite)

Open a **second PowerShell terminal** (leave Terminal 1 running) and start the React frontend:

```powershell
# 1. Navigate into the frontend directory
cd "C:\Users\BAIRE GOWDA\Downloads\CLOUDGUARD\frontend"

# 2. Install Node.js dependencies listed in frontend/package.json
npm install

# 3. Start the Vite development server and keep this terminal running
npm run dev
```

- `npm install` downloads React, Tailwind CSS, Recharts, Three.js, and TypeScript tooling into `frontend/node_modules`.
- `npm run dev` runs Vite using `frontend/vite.config.ts`, which locks the app to **`http://127.0.0.1:5180`** (`strictPort: true`) and automatically proxies `/api/*` requests to **`http://127.0.0.1:8000`**.

### D. Running the Complete Application & Demo Login

| Terminal | Directory | Command | Purpose |
| :--- | :--- | :--- | :--- |
| **Terminal 1 (Backend)** | `backend/` | `uvicorn app.main:app --reload --host 127.0.0.1 --port 8000` | Starts FastAPI API & SQLite access |
| **Terminal 2 (Frontend)** | `frontend/` | `npm run dev` | Starts React application on port `5180` |

1. Start **Terminal 1 (Backend)** first and wait until Uvicorn prints `Application startup complete`.
2. Open **Terminal 2 (Frontend)** and run `npm run dev` until Vite prints `http://localhost:5180/`.
3. Open **`http://127.0.0.1:5180`** in your browser.
4. Click **Sign in** / **Enter Console** to reach `/login`, then click **Sign in** (pre-filled with the non-production local simulation administrator `admin@cloudguard.local` created by `backend/seed.py`).
5. **Stopping the servers:** Press **`Ctrl + C`** inside each PowerShell terminal when finished.

### E. Troubleshooting

| Issue | Resolution |
| :--- | :--- |
| **`python` is not recognized** | Install Python 3.12+ with **Add Python to PATH** checked (or try `py -3.12`), then reopen PowerShell. |
| **`node` / `npm` is not recognized** | Install Node.js LTS (`v18+`), then restart PowerShell so `PATH` refreshes. |
| **`Activate.ps1` execution policy error** | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once in PowerShell, then retry `.\.venv\Scripts\Activate.ps1`. |
| **Port `8000` already in use** | Find and stop the process holding port `8000`: `Get-NetTCPConnection -LocalPort 8000 \| Select-Object OwningProcess`. |
| **Port `5180` already in use** | `vite.config.ts` enforces `strictPort: true`; stop the existing process on `5180` via `Get-NetTCPConnection -LocalPort 5180`. |
| **Backend unavailable / API errors** | Confirm Terminal 1 is still running and test `http://127.0.0.1:8000/api/health` in your browser. |
| **Missing Python modules (`ModuleNotFoundError`)** | Confirm `(.venv)` appears in your prompt, then re-run `python -m pip install -r requirements.txt`. |
| **Missing frontend packages** | Delete nothing in `backend/`; inside `frontend/`, run `npm install` again and restart `npm run dev`. |
| **Database migration or `.env` errors** | Ensure your working directory is `backend/` (where `alembic.ini` sits), run `alembic upgrade head`, and verify `JWT_SECRET_KEY` in `backend/.env` is not `replace-with-*` (do not delete `cloudguard.db`). |

---

## Documentation Links

- **Complete Technical Reference (Rules, Risk Scoring, 31 APIs, DB, Tests):** [architecture/TECHNICAL_REFERENCE.md](architecture/TECHNICAL_REFERENCE.md)
- **System Architecture & Visual Design Records:** [architecture/architecture.md](architecture/architecture.md) · [architecture/](architecture/)
- **Security Audits & P9 Regression Verification:** [P9 Regression Audit Report](testing/CLOUDGUARD_P9_FINAL_APPLICATION_REGRESSION_AUDIT_REPORT.md) · [testing/](testing/)
- **Phase Implementation Reports (P1–P10):** [P10 Cleanup Report](reports/CLOUDGUARD_P10_CLEANUP_IMPLEMENTATION_REPORT.md) · [reports/](reports/)

---

## Limitations & Future Scope

- **Current Limitations:** Evaluates local SQLite simulation JSON only (no live cloud SDK calls); JWT revocation and login rate limiting reside in bounded single-process memory; browser JWTs use Web Storage; compliance frameworks map partial simulated subsets rather than full organizational audits.
- **Future Enhancements:** Read-only AWS STS / Azure / GCP collectors behind existing service interfaces, Redis-backed multi-worker revocation with `HttpOnly` cookies, expanded database/Kubernetes rule packs, and multi-user RBAC workflows.

---

## Academic Context & Author

- **Author:** **Baire Gowda** — Master of Computer Applications (MCA), Chanakya University, Bengaluru
- **Links:** [GitHub Repository](https://github.com/bairegowda1003/CloudGuard-Intelligent-Cloud-Security-Management-System) · [GitHub Profile](https://github.com/bairegowda1003) · [Portfolio](https://bairegowda1003-portfolio.netlify.app)
- **License Note:** *No open-source license file has been added; reuse, redistribution, or modification rights are not granted without author permission.*
