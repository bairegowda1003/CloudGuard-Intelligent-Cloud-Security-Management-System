# CloudGuard – Intelligent Cloud Security Management System

[![Version](https://img.shields.io/badge/version-1.0.0-0f172a?style=flat-square)](docs/reports/CLOUDGUARD_P10_CLEANUP_IMPLEMENTATION_REPORT.md)
[![Mode](https://img.shields.io/badge/mode-LOCAL__SIMULATION-0891b2?style=flat-square)](#simulation-scope)
[![Tests](https://img.shields.io/badge/backend%20tests-57%2F57%20passing-1d4ed8?style=flat-square)](docs/README.md#testing--reproducible-verification-commands)
[![Stack](https://img.shields.io/badge/stack-React%20%7C%20FastAPI%20%7C%20SQLite-1e293b?style=flat-square)](#technology-stack)

**CloudGuard** is a full-stack Cloud Security Posture Management (CSPM) web application built with **React, TypeScript, Three.js, Python FastAPI, SQLAlchemy, and SQLite**. It solves configuration drift and manual cloud-audit blind spots by evaluating persisted resource JSON configurations across 15 deterministic rules, scoring risk contextually, mapping partial compliance controls, guiding remediation approvals, and tracking sanitized security telemetry.

<a id="simulation-scope"></a>
> [!IMPORTANT]
> **LOCAL_SIMULATION Scope:** CloudGuard operates strictly locally (`CLOUD_CONNECTION_STATUS=NOT_CONFIGURED`) using SQLite (`backend/cloudguard.db`). It **does not** scan live AWS/Azure/GCP accounts, remediate real infrastructure, issue official compliance certification, or use ML risk models.

<p align="center">
  <img src="docs/images/cloudguard-welcome.png" alt="CloudGuard Welcome Page with 3D Infrastructure Visualization" width="840" />
</p>

---

## Key Features

- **15-Rule Assessment Engine & Config Editor:** Evaluates simulated S3, IAM, EC2, and Security Group JSON configs, tracks `DETECTED`/`RE_DETECTED`/`RESOLVED` history, and auto-resolves fixed S3 findings on re-scan.
- **Contextual Risk Scoring (`0–10` / `0–100` / `0–100%`):** Assigns `P1–P4` priorities using base scores plus environment criticality, public exposure, and IAM/credential blast radius while keeping `ENGINE` results separate from `SEEDED` demo records.
- **Compliance & Guided Remediation:** Maps rule results (`PASS`/`FAIL`/`NOT_ASSESSED`) across partial simulated subsets of **CIS AWS**, **AWS FSBP**, and **NIST CSF**; generates step-by-step fix guidance with `409` duplicate/resolved guards.
- **Observability & Hardened Auth:** Unifies monitoring telemetry, dynamic alerts, and redacted audit logs (`Unauthenticated Client` normalization) behind PBKDF2 hashing, HS256 JWTs with `jti` logout revocation, `429` throttling, `413` body limits, and Light/Dark themes.

---

## Application Screenshots

| Welcome (3D Scene) | Security Dashboard | Cloud Resources |
| :---: | :---: | :---: |
| ![Welcome](docs/images/cloudguard-welcome.png) | ![Dashboard](docs/images/security-dashboard.png) | ![Resources](docs/images/cloud-resources.png) |
| **Security Findings** | **Assessment & Scan Modal** | **Remediation Centre** |
| ![Findings](docs/images/security-findings.png) | ![Assessment Engine](docs/images/assessment-engine.png) | ![Remediation](docs/images/remediation-centre.png) |
| **Compliance Overview** | **Security Monitoring** | **Audit Logs** |
| ![Compliance](docs/images/compliance-dashboard.png) | ![Monitoring](docs/images/security-monitoring.png) | ![Audit Logs](docs/images/audit-logs.png) |
| **Reports & Exports** | **Settings (Dark Theme)** | **Full Technical Docs** |
| ![Reports](docs/images/reports-dashboard.png) | ![Settings](docs/images/settings-themes.png) | See [docs/README.md](docs/README.md) for all APIs, rules, & testing results. |

---

## Technology Stack & Main Modules

| Layer | Technologies | Core Application Modules (13 Logical Modules) |
| :--- | :--- | :--- |
| **Frontend & 3D** | React 18, TypeScript, Vite 6, Tailwind, Recharts, Three.js / R3F | `Welcome (3D)`, `Login`, `Dashboard`, `Cloud Resources`, `Security Findings`, `Scan History & Engine` |
| **Backend & Auth** | Python 3.12, FastAPI, Pydantic v2, PyJWT (`HS256` + `jti` revocation) | `Security Monitoring`, `Compliance`, `Remediation Centre`, `Reports (CSV/PDF)`, `Audit Logs`, `Settings` |
| **Persistence** | SQLite (`cloudguard.db`), SQLAlchemy 2.0, Alembic (4 revisions) | Normalized 10-table schema with `ENGINE` vs `SEEDED` finding separation & sanitized audit events |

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

## Project Structure

```text
CloudGuard/
├── backend/       # FastAPI REST API, 15 rules, services, Alembic migrations, 57 unittest cases
├── frontend/      # React 18 + TypeScript SPA, lazy routes, Recharts, Three.js hero
├── docs/          # Technical reference (README.md), architecture/, reports/, testing/, images/
├── .gitignore     # Ignores .env*, *.db, .venv, node_modules, frontend/dist
└── README.md      # Project introduction & navigation homepage
```

---

## Installation, Startup & Demo Login (Windows PowerShell)

**Backend (`127.0.0.1:8000`):** Ensure Python `3.12+` is installed, create `backend\.venv`, and install `requirements.txt`. Creating `backend\.env` is optional (CloudGuard falls back to an ephemeral CSPRNG secret if omitted); if copying `.env.example`, **replace the `replace-with-*` `JWT_SECRET_KEY` placeholder** before startup. Run `seed.py` only on a clean database.

```powershell
cd backend; python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt
# Optional: Copy-Item .env.example .env  (must replace JWT_SECRET_KEY placeholder using secrets.token_urlsafe(48))
.\.venv\Scripts\alembic.exe upgrade head; .\.venv\Scripts\python.exe seed.py
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

**Frontend (`127.0.0.1:5180`) & Demo Login:** `frontend/vite.config.ts` preconfigures port `5180` and proxies `/api` to port `8000`. Open a second terminal, run `cd frontend; npm install; npm run dev`, visit **`http://127.0.0.1:5180`**, open `/login`, and click **Sign in** (pre-populated with the non-production simulation account `admin@cloudguard.local` from `backend/seed.py`). Full configuration and `unittest`/`build` commands are in [docs/README.md](docs/README.md#testing--reproducible-verification-commands).

---

## Documentation Links

- **Full Technical Reference & Report Index:** [docs/README.md](docs/README.md) (15 Rules, 31 APIs, Risk/Compliance Formulas, Environment Variables, Test Commands)
- **Architecture & UI Evolution:** [docs/architecture/architecture.md](docs/architecture/architecture.md) · [All Architecture & Visual Docs](docs/architecture/)
- **Verification & Security Audits:** [P9 Final Regression Audit](docs/testing/CLOUDGUARD_P9_FINAL_APPLICATION_REGRESSION_AUDIT_REPORT.md) · [P10 Cleanup Report](docs/reports/CLOUDGUARD_P10_CLEANUP_IMPLEMENTATION_REPORT.md) · [All Reports](docs/reports/)

---

## Limitations & Future Scope

- **Current Limitations:** Evaluates local SQLite simulation JSON only (no live cloud SDK calls); JWT revocation and login rate limiting run in bounded single-process memory; browser JWTs use Web Storage; framework controls cover partial simulated subsets rather than full audits.
- **Future Enhancements:** Read-only AWS STS / Azure / GCP collectors behind existing service interfaces, Redis-backed multi-worker token revocation with `HttpOnly` cookies, expanded database/Kubernetes rule packs, and multi-user RBAC workflows.

---

## Academic Context & Author

- **Author:** **Baire Gowda** — Master of Computer Applications (MCA), Chanakya University, Bengaluru
- **Links:** [GitHub Repository](https://github.com/bairegowda1003/CloudGuard-Intelligent-Cloud-Security-Management-System) · [GitHub Profile](https://github.com/bairegowda1003) · [Portfolio](https://bairegowda1003-portfolio.netlify.app)
- **License Note:** *No open-source license file has been added; reuse, redistribution, or modification rights are not granted without author permission.*
