# CloudGuard – Intelligent Cloud Security Management System

[![Version](https://img.shields.io/badge/version-1.0.0-1e40af?style=flat-square)](docs/reports/CLOUDGUARD_P10_CLEANUP_IMPLEMENTATION_REPORT.md)
[![Environment](https://img.shields.io/badge/mode-LOCAL__SIMULATION-0f766e?style=flat-square)](#important-simulation-notice-local_simulation)
[![Backend Tests](https://img.shields.io/badge/backend%20tests-57%2F57%20passing-15803d?style=flat-square)](docs/reports/CLOUDGUARD_P10_CLEANUP_IMPLEMENTATION_REPORT.md)
[![Stack](https://img.shields.io/badge/stack-React%20%7C%20FastAPI%20%7C%20SQLite-334155?style=flat-square)](#technology-stack)

**CloudGuard** is a full-stack Cloud Security Posture Management (CSPM) web application engineered with **React, TypeScript, Three.js, Python FastAPI, SQLAlchemy, and SQLite**. It evaluates simulated cloud resource configurations across 15 deterministic security rules, scores risk contextually (`0–10` per finding and `0–100` per resource), maps checks to partial compliance framework baselines, guides administrator-approved remediation workflows, and provides unified security observability and hardened JWT authentication.

> [!IMPORTANT]
> ### Important Simulation Notice (`LOCAL_SIMULATION`)
> CloudGuard operates strictly in **`LOCAL_SIMULATION`** mode (`CLOUD_CONNECTION_STATUS=NOT_CONFIGURED`) backed by local SQLite persistence (`backend/cloudguard.db`).
> - It evaluates structured local JSON configurations across simulated S3 Buckets, IAM Users, IAM Policies, EC2 Instances, and Security Groups.
> - **It does not connect to live AWS, Azure, or GCP accounts**, does not store real cloud credentials, does not perform real cloud infrastructure remediation, does not provide official compliance certification, and does not use trained machine-learning models for risk prediction.

<p align="center">
  <img src="docs/images/cloudguard-welcome.png" alt="CloudGuard Welcome Page with Interactive 3D Infrastructure Visualization" width="900" />
</p>

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Problem Statement & Objectives](#problem-statement--objectives)
3. [Key Capabilities](#key-capabilities)
4. [System Architecture](#system-architecture)
5. [Application Modules](#application-modules)
6. [Security Assessment Engine & 15 Detection Rules](#security-assessment-engine--15-detection-rules)
7. [Risk Scoring & Prioritization](#risk-scoring--prioritization)
8. [Compliance Assessment](#compliance-assessment)
9. [Remediation Workflow & Guidance](#remediation-workflow--guidance)
10. [Security Observability & Monitoring](#security-observability--monitoring)
11. [Authentication & Security Hardening](#authentication--security-hardening)
12. [Technology Stack](#technology-stack)
13. [Application Screenshots](#application-screenshots)
14. [Installation & Local Setup (Windows PowerShell)](#installation--local-setup-windows-powershell)
15. [Demo Login Instructions](#demo-login-instructions)
16. [API Reference](#api-reference)
17. [Database Design Overview](#database-design-overview)
18. [Testing & Verification Results](#testing--verification-results)
19. [Security Considerations & Project Limitations](#security-considerations--project-limitations)
20. [Future Scope](#future-scope)
21. [Repository Structure](#repository-structure)
22. [Documentation & Implementation Reports](#documentation--implementation-reports)
23. [Academic Context & Author](#academic-context--author)

---

## Project Overview

Modern cloud environments frequently suffer from high-impact misconfigurations—publicly readable object storage, wildcard IAM administrative privileges, stale access keys, unencrypted volumes, and internet-exposed SSH/RDP ports. Security teams need unified visibility that links raw resource configurations to rule-based evidence, contextual risk priority, framework controls, remediation guidance, and an immutable audit trail.

CloudGuard implements this complete CSPM workflow end-to-end inside a self-contained local environment:
- **Deterministic Rule Evaluation:** Evaluates real persisted resource JSON payloads rather than displaying static mock metrics, automatically creating new findings, recording `RE_DETECTED` events, and auto-resolving fixed findings when simulated configurations are hardened.
- **Separation of Demonstration & Engine Data:** Keeps baseline `SEEDED` demo findings distinct from `ENGINE` findings produced by the assessment engine so posture percentages (`0–100%`) and compliance scores reflect genuine rule evaluations.
- **Enterprise Interface Architecture:** Features a responsive Light/Dark design system (`cloudguard-frontend`), route-level code splitting, Recharts analytics dashboards, print-optimized PDF/CSV exports, and an interactive Three.js / React Three Fiber 3D welcome scene with WebGL fallback.

---

## Problem Statement & Objectives

### Problem Statement
Small security teams and academic/prototype cloud security projects often rely either on disconnected scripts that print raw JSON warnings or static dashboards with hardcoded numbers. Without contextual prioritization, explainable remediation steps, configuration-state tracking across scans, and authenticated audit trails, operators struggle to verify whether a configuration fix actually reduced organizational risk.

### Project Objectives
1. Build a modular, decoupled CSPM architecture with strict separation between the React presentation tier, FastAPI business services, and SQLite/Alembic persistence.
2. Implement a deterministic Python security rule engine evaluating simulated AWS-style S3, IAM, EC2, and Security Group configurations.
3. Quantify severity using transparent contextual risk scoring (`P1–P4` triage tiers, `0–10` finding scores, `0–100` resource risk index, and `0–100%` security posture).
4. Map engine rules to simulated control subsets from **CIS AWS Foundations Benchmark**, **AWS Foundational Security Best Practices**, and **NIST CSF** without fabricating `PASS` counts for unassessed controls.
5. Enforce human-in-the-loop governance over remediation proposals (`PENDING` -> `APPROVED` / `REJECTED` -> `SIMULATED_APPLIED`) alongside sanitized authentication and activity auditing.

---

## Key Capabilities

| Area | Implemented Capabilities |
| :--- | :--- |
| **3D Entry & Theme System** | React Three Fiber interactive infrastructure cluster (`CloudGuardScene3D`) with continuous SVG fallback before WebGL readiness, reduced-motion support, and synchronized Light/Dark modes. |
| **Rule-Based Assessment** | 15 Python rules across 5 resource categories with interactive configuration editor (`cg-sim-*` S3 settings) triggering automatic finding detection and resolution on re-scan. |
| **Contextual Risk Scoring** | Centralized `risk_scoring_service.py` computing exposure, blast radius, encryption/logging weight, `P1–P4` priority, per-resource Risk Index (`0–100`), and overall Security Posture (`0–100%`). |
| **Compliance Assessment** | Persistent per-rule `PASS`, `FAIL`, and `NOT_ASSESSED` history mapped across partial simulated subsets of CIS AWS (`12` controls), AWS FSBP (`13` controls), and NIST CSF (`10` controls). |
| **Remediation Guidance** | Structured *Why It Matters*, security impact, step-by-step fix instructions, current vs. recommended config comparison, duplicate `PENDING` conflict guards (`409`), and audit logging. |
| **Observability & Audit** | Unified monitoring dashboard, live notification bell alerts, resource activity timelines, secret-redacted audit logs (`AUTH_LOGIN_SUCCESS`, `AUTH_LOGIN_FAILED`, `AUTH_LOGOUT`, `401` tracking), and anonymous attribution (`Unauthenticated Client`). |
| **Reporting & Hardening** | Live SQLite executive reports with CSV download and multi-page Print/Save-to-PDF layout; HS256 JWT revocation on logout, login sliding-window rate limiting (`429`), request body limits (`413`), and security headers. |

---

## System Architecture

CloudGuard follows a layered single-workspace client-server architecture designed for local simulation while isolating domain services so live cloud collectors can be introduced behind existing service interfaces later.

```mermaid
flowchart TB
    subgraph Client["Frontend Layer (React 18 + TypeScript + Vite :5180)"]
        UI["13 UI Modules & Route-Level Lazy Pages"]
        Three["Three.js / R3F 3D Hero + SVG Fallback"]
        Charts["Recharts Analytics & PDF/CSV Reports"]
    end

    subgraph API["Backend API Layer (FastAPI + Uvicorn :8000)"]
        MW["Middleware: SecurityHeaders -> CORS -> AuthBodyLimit (16 KB)"]
        AuthDeps["Auth & Rate Limit: HS256 JWT + JTI Revocation + Sliding Window"]
        Routers["13 REST Routers (/api/*)"]
    end

    subgraph Services["Domain Service Layer (Python)"]
        Assess["assessment_service (15 Rules + Config Normalizer)"]
        Risk["risk_scoring_service (P1-P4 + Risk Index + Posture)"]
        Comp["compliance_service (CIS / FSBP / NIST Subset Mapping)"]
        Rem["remediation_guidance_service (Guidance + Approval Workflow)"]
        Obs["observability_service & audit_service (Telemetry + Redaction)"]
    end

    subgraph Data["Persistence Layer (SQLite + Alembic)"]
        DB[("cloudguard.db<br/>10 Domain Tables")]
    end

    Client -- "HTTPS/HTTP + Bearer JWT" --> MW
    MW --> AuthDeps --> Routers
    Routers --> Assess & Risk & Comp & Rem & Obs
    Assess --> Risk
    Assess & Risk & Comp & Rem & Obs --> DB
```

For earlier baseline architectural notes, see [docs/architecture/architecture.md](docs/architecture/architecture.md).

---

## Application Modules

CloudGuard exposes **13 functional modules** across public entry and authenticated navigation (authenticated pages use `React.lazy` route splitting with a shared `<Suspense>` loading state in `frontend/src/App.tsx`):

| # | Route | Module | Primary Purpose |
| :--- | :--- | :--- | :--- |
| 1 | `/welcome` | **Welcome & 3D Entry** | Interactive 3D cloud-security scene (`CloudGuardScene3D`) with SVG fallback, `LOCAL_SIMULATION` positioning, and theme toggle. |
| 2 | `/login` | **Authentication** | JWT sign-in with demo credentials helper, show/hide password toggle, uniform `401` handling, and `429` throttle awareness. |
| 3 | `/dashboard` | **Security Dashboard** | Executive posture KPIs (`Security Posture %`, `Risk Index`, open `ENGINE` findings, `P1–P4` distribution), Recharts visuals, and quick assessment trigger. |
| 4 | `/resources` | **Cloud Resources** | Filterable inventory of 14 simulated resources, resource Risk Index (`0–100`), detail inspection modal, activity timeline, and S3 configuration editor. |
| 5 | `/findings` | **Security Findings** | Searchable queue of `ENGINE` and `SEEDED` findings with `P1–P4`/severity/source/category filters and detailed guidance dialog. |
| 6 | `/scans` | **Scan History** | Chronological history of `CG-ASSESS-*` and historical scan runs with inspect modals (`Resources`, `Rules Checked`, `Not Assessed`, linked findings). |
| 7 | `/dashboard` & `/scans` | **Assessment Engine** | Triggers deterministic full or category-filtered evaluations (`POST /api/scans/assessment`) and persists per-rule evidence. |
| 8 | `/compliance` | **Compliance** | Framework summary cards (`CIS AWS`, `AWS FSBP`, `NIST CSF`), `Compliant` / `Non-Compliant` / `Not Assessed` counts, and control-level breakdown. |
| 9 | `/monitoring` | **Security Monitoring** | Active P1/Critical alerts, historical posture/risk/compliance trend charts, unified event stream (with optional `RE_DETECTED`), and system telemetry. |
| 10 | `/remediation` | **Remediation Centre** | Workflow queue (`PENDING`, `APPROVED`, `SIMULATED_APPLIED`, `REJECTED`), *Before vs. After* config guidance, and resolved-finding action guards. |
| 11 | `/reports` | **Reports & Exports** | Live SQLite executive summary, findings catalog, category breakdown, CSV export (`text/csv`), and print-formatted multi-page PDF export. |
| 12 | `/audit-logs` | **Audit Logs** | Filterable trail of authentication events, configuration edits, scans, and remediation decisions with redacted metadata inspection modal. |
| 13 | `/settings` | **Settings & Themes** | Light / Dark / System theme controls, persisted simulation badge & compact table preferences, and read-only SQLite environment configuration. |

---

## Security Assessment Engine & 15 Detection Rules

The Python engine (`backend/app/services/assessment_service.py`) normalizes stored resource configurations (`CloudResource.configuration_json`) and evaluates all applicable enabled rules per resource category (`S3_BUCKET`, `IAM_USER`, `IAM_POLICY`, `EC2_INSTANCE`, `SECURITY_GROUP`, plus cross-resource `LOG-001`):

| Rule ID | Severity | Resource Category | Security Domain | Rule Title |
| :--- | :--- | :--- | :--- | :--- |
| `IAM-001` | `CRITICAL` | `IAM_POLICY` | Identity & Access | Wildcard Administrative Policy Permissions |
| `IAM-002` | `HIGH` | `IAM_USER` | Identity & Access | IAM User MFA Enforcement |
| `IAM-003` | `HIGH` | `IAM_USER` | Identity & Access | Excessive IAM User Permissions |
| `IAM-004` | `HIGH` | `IAM_USER` | Identity & Access | IAM Access Key Rotation (>90 Days) |
| `STO-001` | `CRITICAL` | `S3_BUCKET` | Storage Security | Public Storage Bucket Exposure |
| `STO-002` | `HIGH` | `S3_BUCKET` | Data Protection | Storage Bucket Encryption at Rest |
| `STO-003` | `LOW` | `S3_BUCKET` | Storage Security | Storage Bucket Object Versioning |
| `STO-004` | `MEDIUM` | `S3_BUCKET` | Logging & Monitoring | Storage Bucket Access Logging |
| `NET-001` | `CRITICAL` | `SECURITY_GROUP` | Network Security | Unrestricted Public SSH Access (Port 22) |
| `NET-002` | `CRITICAL` | `SECURITY_GROUP` | Network Security | Unrestricted Public RDP Access (Port 3389) |
| `NET-003` | `HIGH` | `SECURITY_GROUP` | Network Security | Broad Public Inbound Port Range Exposure |
| `CMP-001` | `MEDIUM` | `EC2_INSTANCE` | Compute Hardening | EC2 Instance Metadata Service v2 (IMDSv2) |
| `CMP-002` | `MEDIUM` | `EC2_INSTANCE` | Data Protection | EC2 EBS Volume Encryption |
| `CMP-003` | `LOW` | `EC2_INSTANCE` | Logging & Monitoring | EC2 Detailed Monitoring Telemetry |
| `LOG-001` | `HIGH` | `ALL` | Logging & Monitoring | Resource Audit Logging Configuration |

When a simulated resource configuration (such as `cg-sim-customer-exports-s3`) is modified through the authenticated configuration editor (`POST /api/resources/{resource_id}/configuration`), the next scan re-evaluates the updated JSON, updates `scan_rule_results`, records resolution history in `scan_finding_events`, and transitions the finding (`OPEN` -> `RESOLVED`) while preserving historical detection evidence.

---

## Risk Scoring & Prioritization

All scoring formulas are centralized in `backend/app/services/risk_scoring_service.py` across three clearly separated scales:

| Metric | Scale | Calculation Summary |
| :--- | :--- | :--- |
| **Finding Risk Score** | `0 – 10` | Starts from the deterministic base rule score (`0.5–10.0`) and applies bounded contextual adjustments for **Environment Criticality** (`+0.5` Production Simulated / `-0.4` Staging-Development-Sandbox), **Direct Public Exposure** (`+0.5`), and **Privilege / Credential Blast Radius** (`+0.2` to `+0.4`), persisting human-readable score factors and reasons. |
| **Resource Risk Index** | `0 – 100` | Aggregates open findings attached to a simulated resource into a per-asset risk score (`risk_score`) and severity grade (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `NONE`), prioritizing `ENGINE` findings when present. |
| **Security Posture** | `0 – 100%` | Computes environment posture from active assessment evaluations while excluding `SEEDED` demo records when `ENGINE` assessments exist. |

Triage priorities (`P1` Critical, `P2` High, `P3` Medium, `P4` Low) drive alert surfacing, Findings sorting, and Remediation ordering.

---

## Compliance Assessment

The compliance service (`backend/app/services/compliance_service.py`) maps CloudGuard's 15 engine rules to **simulated, partial subsets** of three industry frameworks using persisted `scan_rule_results` (`PASS`, `FAIL`, `NOT_ASSESSED`):

| Framework Code | Framework Name | Coverage Scope | Mapped Controls (Simulated Subset) |
| :--- | :--- | :--- | :--- |
| `CIS_AWS` | CIS AWS Foundations Benchmark | Simulated Subset (`v1.5 Alignment`) | `12` controls |
| `AWS_FSBP` | AWS Foundational Security Best Practices | Simulated Subset | `13` controls |
| `NIST_CSF` | NIST Cybersecurity Framework | Simulated Subset (`v1.1 Categories`) | `10` controls |

**Compliance Integrity Rules:**
- **Never counts `NOT_ASSESSED` as `PASS`:** Unchecked controls remain excluded from the compliant denominator/numerator and are shown separately.
- **Excludes `SEEDED` Findings:** Only persisted `ENGINE` scan results feed framework scores.
- **Explicit Partial Disclaimer:** All UI cards, API payloads, and PDF/CSV reports explicitly label compliance percentages as simulated partial coverage rather than formal audit certification.

---

## Remediation Workflow & Guidance

`backend/app/services/remediation_guidance_service.py` pairs each of the 15 rule IDs with structured advisory content and human-approved workflow state transitions:

- **Contextual Guidance:** Displays *Why It Matters*, security impact, numbered remediation steps, *Current vs. Recommended* JSON attributes derived from actual resource records (never fabricated; unsupported fields display `Not Available` / `Not Assessed`), operational warnings, and expected compliance/risk impact.
- **Workflow Safety Controls:**
  - `POST /api/remediations/propose` rejects duplicate `PENDING` proposals (`409`) and rejects proposals against already `RESOLVED` or `ACCEPTED_RISK` findings (`409`).
  - Existing historical proposals whose linked findings were resolved through configuration updates (such as `REM-007` linked to resolved `CG-ENG-STO-001-001`) are preserved in SQLite for audit traceability while UI approval/apply buttons are guarded.
  - `APPROVE`, `REJECT`, and `SIMULATED_APPLIED` update only local workflow metadata in SQLite and record audit events (`REMEDIATION_PROPOSED_SIMULATED`, `REMEDIATION_SIMULATED_APPLIED`, etc.) without mutating live cloud infrastructure.

---

## Security Observability & Monitoring

Implemented across `observability_service.py`, `monitoring.py`, `MonitoringPage.tsx`, `TopHeader.tsx`, and `ResourceDetailDialog.tsx`:

- **Unified Security Event Stream (`GET /api/monitoring/events`):** Correlates `AuditLog`, `ScanFindingEvent`, and `ScanRun` into a normalized chronological feed filterable by category (including `AUTH`) and severity, with noisy `RE_DETECTED` events excluded by default unless requested.
- **Active Security Alerts (`GET /api/monitoring/alerts`):** Highlights open `ENGINE` P1/Critical findings, failed scans, simulated configuration modifications, and pending remediation proposals; drives the header notification bell dynamically.
- **Resource Activity Timeline (`GET /api/resources/{resource_id}/timeline`):** Combines config edits, detections/resolutions, assessments, and remediation actions inside the Resource Detail modal.
- **Historical Trends & System Telemetry (`GET /api/monitoring/overview`):** Charts historical Posture `%`, Scan Risk Index, and Compliance `%` alongside live SQLite counts, Alembic revision status, and rule registry count.

---

## Authentication & Security Hardening

Security controls verified in `backend/app/core/config.py`, `security.py`, `rate_limit.py`, `deps.py`, `auth.py`, `audit_service.py`, and `main.py`:

- **PBKDF2 Password Hashing & Constant-Time Protection:** Salted PBKDF2-HMAC-SHA256 verification with dummy-hash execution on unknown/inactive users to eliminate account-enumeration timing differences (`401` responses are identical across invalid email, inactive account, and wrong password).
- **HS256 JWT + JTI Revocation on Logout:** Every issued token carries a unique `jti` claim; `POST /api/auth/logout` adds the `jti` to a bounded, thread-safe in-memory revocation store (automatically pruned on expiry) so replaying a logged-out JWT immediately returns `401`.
- **Login Rate Limiting & Input Guards:** `/api/auth/demo-login` applies a thread-safe sliding-window limiter (`AUTH_RATE_LIMIT_MAX_ATTEMPTS=5` / `60s`, returning `429` + `Retry-After`) alongside length validation (`DemoLoginRequest`) and an ASGI `16 KB` (`AUTH_MAX_REQUEST_BODY_BYTES`) authentication body limit (`413`).
- **HTTP Security Headers & Strict CORS:** Enforces `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, `Cache-Control: no-store` on `/api/auth/*`, and explicit origin allowlisting (`http://127.0.0.1:5180`, `http://localhost:5180`).
- **Sanitized Audit Trail & Coalescing:** Recursively redacts sensitive keys (`password`, `token`, `jwt`, `authorization`, `secret`, `api_key`, etc.) and embedded Bearer/JWT strings before storage and on read; coalesces repeated `401` events (`30s` bounded cache) and normalizes failed-login attribution to `Unauthenticated Client` while keeping `attempted_principal` in sanitized metadata.
- **API Docs Toggle (`ENABLE_API_DOCS`):** Defaults to `True` in `LOCAL_SIMULATION`; setting `ENABLE_API_DOCS=false` disables both `/api/docs` and `/api/openapi.json` (`404`).

---

## Technology Stack

| Layer | Technologies & Versions | Purpose |
| :--- | :--- | :--- |
| **Frontend Core** | React `18.3.1`, TypeScript `5.7.2`, Vite `6.0.5`, React Router `7.1.1` | SPA shell, lazy route code splitting, typed API client |
| **UI, Icons & Charts** | Tailwind CSS `3.4.17`, Radix UI (`@radix-ui/react-dialog`, `@radix-ui/react-tooltip`), Lucide React `0.469.0`, Motion `11.15.0`, Recharts `2.15.0` | Light/Dark design tokens, accessible dialogs, responsive analytics & print layouts |
| **3D Visualization** | Three.js `0.187.0`, `@react-three/fiber` `8.18.0`, `@react-three/drei` `9.122.0` | Interactive 3D cloud infrastructure welcome scene with WebGL detection & SVG fallback |
| **Backend API** | Python `3.12`, FastAPI `0.115.6`, Uvicorn `0.34.0`, Pydantic `2.10.4`, Pydantic Settings `2.7.1` | REST API layer, request/response schemas, ASGI security middleware |
| **Security & Auth** | PyJWT `2.10.1`, Python `hashlib.pbkdf2_hmac` | HS256 JWT issuance/verification, JTI revocation, PBKDF2 hashing |
| **Database & Migrations** | SQLite (`cloudguard.db`), SQLAlchemy `2.0.36`, Alembic `1.14.0` | Normalized 10-table persistence and schema migration history |

---

## Application Screenshots

All screenshots below were captured directly from the running CloudGuard `v1.0` (`LOCAL_SIMULATION`) application on `127.0.0.1:5180`.

| Welcome Page (3D Visualization) | Security Overview Dashboard |
| :---: | :---: |
| ![Welcome 3D](docs/images/cloudguard-welcome.png) | ![Security Dashboard](docs/images/security-dashboard.png) |
| *Interactive 3D infrastructure core with SVG pre-mount continuity* | *Posture score (`66.7%`), P1–P4 breakdown, Recharts analytics, `v1.0` footer* |

| Cloud Resources Inventory | Security Findings Queue |
| :---: | :---: |
| ![Cloud Resources](docs/images/cloud-resources.png) | ![Security Findings](docs/images/security-findings.png) |
| *14 simulated resources with Resource Risk Index (`0–100`) & config editor* | *ENGINE vs. SEEDED findings with P1–P4 priority and contextual `0–10` risk* |

| Scan History & Assessment Engine Modal | Remediation Centre |
| :---: | :---: |
| ![Assessment Engine](docs/images/assessment-engine.png) | ![Remediation Centre](docs/images/remediation-centre.png) |
| *`CG-ASSESS-008` rule run inspect modal showing evaluated & not-assessed checks* | *Step-by-step guidance, `LOCAL_SIMULATION` guardrails, and resolved-finding lock* |

| Compliance Assessment | Security Monitoring & Telemetry |
| :---: | :---: |
| ![Compliance Dashboard](docs/images/compliance-dashboard.png) | ![Security Monitoring](docs/images/security-monitoring.png) |
| *CIS AWS, AWS FSBP, and NIST CSF partial simulated subset percentages* | *Historical posture/compliance trends, active alerts, and system telemetry* |

| Audit Logs (Sanitized Trail) | Reports & CSV / PDF Export |
| :---: | :---: |
| ![Audit Logs](docs/images/audit-logs.png) | ![Reports Dashboard](docs/images/reports-dashboard.png) |
| *Authentication & action trail with automatic credential/JWT redaction* | *Live SQLite report compilation with CSV and print-formatted PDF export* |

| Settings & Dark Theme Showcase |
| :---: |
| ![Settings Dark Theme](docs/images/settings-themes.png) |
| *Synchronized Enterprise Dark Mode, `LOCAL_SIMULATION` status cards, and persisted SQLite preferences* |

---

## Installation & Local Setup (Windows PowerShell)

### Prerequisites
- **Python 3.12+** (`python --version`)
- **Node.js 18+ & npm** (`node --version`, `npm --version`)

### 1. Clone the Repository
```powershell
git clone https://github.com/bairegowda1003/CloudGuard-Intelligent-Cloud-Security-Management-System.git
cd CloudGuard-Intelligent-Cloud-Security-Management-System
```

### 2. Backend Setup (FastAPI + SQLite on Port `8000`)
```powershell
cd backend

# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install Python dependencies
pip install -r requirements.txt

# Copy environment template (optional — see JWT configuration requirement below; never commit .env)
Copy-Item .env.example .env
```

If you create `backend/.env`, **you must replace** the `JWT_SECRET_KEY=replace-with-a-cryptographically-random-secret-key` placeholder inside `backend/.env` with a strong random value (at least 32 characters) **before running migrations or starting the server**, because `backend/app/core/config.py` rejects `replace-with-*` placeholders on startup. Generate a local key in PowerShell and paste it privately into `backend/.env` (without echoing or committing real secrets):

```powershell
# Generate a local key locally and copy the output into JWT_SECRET_KEY inside backend\.env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

- **Development Alternative (No `.env` File):** If you omit `backend/.env`, CloudGuard automatically generates an ephemeral per-process CSPRNG secret (`secrets.token_urlsafe(48)`) in memory for local testing—tokens simply invalidate whenever Uvicorn restarts.
- **Git Hygiene:** `.gitignore` ignores `.env` and `.env.*` (only `.env.example` is tracked) so local secrets are never committed.

Apply database migrations and run initial seeding **only on a new/empty database** (see safety note below):
```powershell
# Apply all Alembic migrations to cloudguard.db
.\.venv\Scripts\alembic.exe upgrade head

# Initial database seed only (populate baseline simulation data on first setup)
.\.venv\Scripts\python.exe seed.py

# Start FastAPI server on http://127.0.0.1:8000
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

> [!NOTE]
> **Database Seeding Caution:** `backend/seed.py` uses idempotent existence checks for baseline records, but you should run it **only during initial setup on a clean database** so you do not mix baseline sample timestamps or reset expectations on an already-assessed workspace.

### 3. Frontend Setup (React + Vite on Port `5180`)
Open a second PowerShell terminal in the repository root:
```powershell
cd frontend

# Install Node dependencies
npm install

# Start Vite development server (port 5180 and /api proxy to 127.0.0.1:8000 are preconfigured in vite.config.ts)
npm run dev
```

Vite reads [frontend/vite.config.ts](frontend/vite.config.ts) (`port: 5180`, `strictPort: true`, and `/api` proxy to `http://127.0.0.1:8000`). Open **`http://127.0.0.1:5180`** in your browser. Backend Swagger docs (when `ENABLE_API_DOCS=true`) are served at **`http://127.0.0.1:8000/api/docs`**.

### Environment Configuration Reference (`backend/app/core/config.py`)

| Variable | Verified Default | Description |
| :--- | :--- | :--- |
| `JWT_SECRET_KEY` | Ephemeral CSPRNG fallback (`48` bytes URL-safe) | HMAC signing key; must be >= 32 characters and never `replace-with-*`. |
| `JWT_ALGORITHM` | `"HS256"` | Allowed JWT algorithms: `HS256`, `HS384`, `HS512`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime in minutes (validated range: `1–1440`). |
| `AUTH_RATE_LIMIT_MAX_ATTEMPTS` | `5` | Maximum failed login attempts allowed per sliding window. |
| `AUTH_RATE_LIMIT_WINDOW_SECONDS` | `60` | Sliding-window duration (seconds) for login throttling (`429`). |
| `AUTH_MAX_REQUEST_BODY_BYTES` | `16384` | Maximum allowed payload size (16 KB) on `/api/auth/*` (`413`). |
| `ENABLE_API_DOCS` | `True` | Serves `/api/docs` & `/api/openapi.json` when `True`; disables both (`404`) when `False`. |
| `CORS_ORIGINS` | `["http://127.0.0.1:5180", "http://localhost:5180"]` | Explicit development origin allowlist enforced by `CORSMiddleware`. |

---

## Demo Login Instructions

CloudGuard runs strictly locally with a single seeded demonstration administrator (`SECURITY_ADMIN`):
1. Start both the backend (`127.0.0.1:8000`) and frontend (`127.0.0.1:5180`).
2. Navigate to `http://127.0.0.1:5180/login` (or click **Sign in** / **Enter Console** from `/welcome`).
3. Click **Sign in** (the local demo login form pre-populates the non-production simulation credentials configured in `backend/seed.py` for `admin@cloudguard.local`, role `SECURITY_ADMIN`, solely for local demonstration testing—**not intended for production use**; if modified, click **Reset demo creds** to restore them).

---

## API Reference

All routes except `/api/health`, `/api/auth/demo-login`, and optional API documentation (`/api/docs`, `/api/openapi.json` controlled by `ENABLE_API_DOCS`) enforce Bearer JWT authentication (`Depends(get_current_user)`).

| Group | Method & Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| **System** | `GET /api/health` | Public | Minimal liveness, `version` (`1.0.0`), `environment_mode`, DB connectivity |
| **Auth** | `POST /api/auth/demo-login` | Public | Credential verification + HS256 JWT (`jti`) issuance |
| | `GET /api/auth/me` | JWT | Current authenticated user profile |
| | `POST /api/auth/logout` | JWT | Revokes active `jti` on backend and logs `AUTH_LOGOUT` |
| **Dashboard** | `GET /api/dashboard/summary` | JWT | Posture score, resource/finding KPIs, latest scan metrics |
| | `GET /api/dashboard/analytics` | JWT | Trend points, severity breakdown, recent audit feed |
| **Resources** | `GET /api/resources` | JWT | Paginated/filtered simulated cloud resources |
| | `GET /api/resources/{resource_id}` | JWT | Resource configuration, findings, risk summary |
| | `GET /api/resources/{resource_id}/timeline` | JWT | Chronological activity timeline for a single resource |
| | `POST /api/resources/{resource_id}/configuration` | JWT | Validated simulated S3 configuration update + audit event |
| **Assessment** | `GET /api/assessment/rules` | JWT | Catalog of all 15 deterministic detection rules |
| | `GET /api/assessment/summary` | JWT | Latest assessment engine status and coverage counts |
| | `POST /api/scans/assessment` | JWT | Runs simulated rule engine across persisted resources |
| **Scans** | `GET /api/scans` | JWT | Scan run history |
| | `GET /api/scans/{scan_id}` | JWT | Detailed scan run metrics |
| | `GET /api/scans/{scan_id}/findings` | JWT | Linked findings & rule events for a scan run |
| **Findings** | `GET /api/findings` | JWT | Prioritized/filterable security findings queue |
| | `GET /api/findings/{finding_id}` | JWT | Detailed evidence, risk factors, compliance controls, guidance |
| **Compliance** | `GET /api/compliance/overview` | JWT | Framework summaries (`CIS_AWS`, `AWS_FSBP`, `NIST_CSF`) |
| | `GET /api/compliance/frameworks/{framework_code}` | JWT | Control-level assessment status & resource checks |
| **Remediation** | `GET /api/remediations` | JWT | Remediation workflow queue with structured guidance |
| | `POST /api/remediations/propose` | JWT | Proposes guidance-backed remediation (`409` if duplicate/resolved) |
| | `POST /api/remediations/{remediation_id}/decision` | JWT | Administrator `APPROVE` / `REJECT` decision |
| | `POST /api/remediations/{remediation_id}/apply-simulation` | JWT | Records `SIMULATED_APPLIED` state locally (never alters AWS) |
| **Monitoring** | `GET /api/monitoring/overview` | JWT | Telemetry, alerts count, historical posture & compliance trends |
| | `GET /api/monitoring/events` | JWT | Categorized security event feed (optional `RE_DETECTED`) |
| | `GET /api/monitoring/alerts` | JWT | Active high-severity/alert queue powering topbar notifications |
| **Audit / Reports** | `GET /api/reports/overview` | JWT | Compiled live SQLite report + compliance payload |
| | `GET /api/audit-logs` | JWT | Filterable, secret-redacted audit trail |
| **Settings** | `GET /api/settings` | JWT | System metadata, preferences, simulated accounts, read-only settings |
| | `POST /api/settings/preferences` | JWT | Persists `display_simulation_badges` and `compact_table_density` |

---

## Database Design Overview

`backend/cloudguard.db` is managed via 4 Alembic migrations (`b7bc5b8572f2` head) across **10 normalized domain tables** plus `alembic_version`:

| Table | Role | Key Relationships |
| :--- | :--- | :--- |
| `users` | Local demo security administrator (`pbkdf2_hmac` password hashes) | Referenced by `audit_logs`, `remediation_actions` |
| `cloud_accounts` | Simulated account sandbox metadata (`sim-local-0001-sandbox`) | Parent of `cloud_resources`, `scan_runs` |
| `cloud_resources` | Simulated S3, IAM, EC2, Security Group inventories + JSON config + risk index | Parent of `security_findings`, `scan_finding_events`, `scan_rule_results` |
| `scan_runs` | Seeded historical snapshots and live rule-engine assessment runs | Parent of `security_findings`, `scan_finding_events`, `scan_rule_results` |
| `security_findings` | `ENGINE` & `SEEDED` findings, contextual risk scores, `P1–P4`, evidence JSON | Linked to `cloud_resources`, `scan_runs`, `remediation_actions` |
| `scan_finding_events` | Historical lifecycle transitions (`DETECTED`, `RE_DETECTED`, `RESOLVED`) | Linked to `scan_runs`, `security_findings`, `cloud_resources` |
| `scan_rule_results` | Persisted per-rule `PASS` / `FAIL` / `NOT_ASSESSED` compliance evidence | Linked to `scan_runs`, `cloud_resources` |
| `remediation_actions` | Human-approved remediation workflow queue & structured fix payloads | Linked to `security_findings`, `users` (`approved_by`) |
| `audit_logs` | Sanitized authentication, config change, assessment, and workflow trail | Linked optionally to `users` |
| `application_settings` | Read-only baseline metadata + persisted UI preferences | Key/value settings table |

---

## Testing & Verification Results

CloudGuard separates **automated isolated-database tests** (for write mutations, auth edge cases, rate limits, and rule accuracy), **live read-only browser/API regression checks** (to preserve live `cloudguard.db` records), and **P10 final release checks**:

### Baseline P9 Regression Audit ([CLOUDGUARD_P9_FINAL_APPLICATION_REGRESSION_AUDIT_REPORT.md](docs/testing/CLOUDGUARD_P9_FINAL_APPLICATION_REGRESSION_AUDIT_REPORT.md))
- **Live Browser Verification:** **13 / 13 modules passed** against live FastAPI & Vite servers with `0` JavaScript console errors, `0` uncaught exceptions, `0` unexpected API HTTP errors, and verified Light/Dark theme switching.
- **Automated Backend Suite:** **56 / 56 `unittest` cases passed** across `9` test modules (`test_assessment_engine.py`, `test_assessment_rules.py`, `test_auth_audit.py`, `test_auth_hardening.py`, `test_compliance.py`, `test_observability.py`, `test_remediation_guidance.py`, `test_resource_config_editor.py`, `test_risk_scoring.py`).
- **Frontend Build & Responsive Layout:** `npm run typecheck` and `npm run build` passed (`exit 0`); mobile viewports (`390x844`) across Dashboard, Audit Logs, Monitoring, and Reports showed `0` horizontal overflow (`scrollWidth === 390`).
- **Exports & Auth Security:** CSV blob generation and clean 3-page Print-to-PDF export (`463,250` bytes, no blank trailing page) verified; live JWT revocation (`POST /api/auth/logout` -> `401` on replay) and CORS origin allowlisting verified.
- **SQLite Integrity (Read-Only):** `PRAGMA integrity_check` returned `ok` with `0` foreign-key violations (`PRAGMA foreign_key_check`).

### P10 Final Cleanup Verification ([CLOUDGUARD_P10_CLEANUP_IMPLEMENTATION_REPORT.md](docs/reports/CLOUDGUARD_P10_CLEANUP_IMPLEMENTATION_REPORT.md))
- **Automated Backend Suite:** Expanded to **57 / 57 passing** (added `test_16_p10_version_and_api_docs_toggle` verifying `VERSION == "1.0.0"` and `ENABLE_API_DOCS=False` -> `404` on `/api/docs` and `/api/openapi.json`).
- **Frontend Production Build (`vite build`):** Re-verified after adding `React.lazy` route splitting (`index` bundle reduced from `1,122.47 kB` to **`456.46 kB`** minified / `144.12 kB` gzip; 10 separate lazy page chunks `9.25–46.48 kB`).
- **Live Browser & API Re-verification:** All 13 modules, `v1.0` labeling, `3D Canvas + SVG fallback continuity`, and `LOCAL_SIMULATION` notices verified cleanly (`0` console/page/HTTP errors).

*Scope Note:* Database-mutating actions (`POST /api/scans/assessment`, configuration writes that alter S3 state, `POST /api/remediations/*`, repeated failed logins triggering `429`) were tested in isolated in-memory SQLite databases inside the automated `unittest` suite rather than overwriting the seeded live `cloudguard.db`.

### Reproducible Verification Commands (Windows PowerShell)

```powershell
# Backend automated test suite (57 tests against isolated in-memory SQLite DBs)
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Frontend TypeScript check & production bundle build
cd ..\frontend
npm run typecheck
npm run build
```

---

## Security Considerations & Project Limitations

1. **Simulation Boundary (`LOCAL_SIMULATION` Only):** No `boto3` STS/AWS/Azure/GCP SDK calls are executed; all assessments evaluate structured JSON configurations stored locally in SQLite.
2. **Single-Process In-Memory Security Stores:** JWT revocation (`security.py`) and login rate limiting (`rate_limit.py`) reside in bounded thread-safe process memory suited for single-process local demonstrations; multi-worker production deployments would require Redis or a database-backed store.
3. **Browser Token Storage:** The SPA persists the demo JWT in Web Storage (`sessionStorage` / `localStorage`) for local demonstration ergonomics; production deployments should migrate to `HttpOnly`, `SameSite`, `Secure` cookies.
4. **Partial Compliance Scope:** The 35 simulated controls across CIS AWS, AWS FSBP, and NIST CSF provide educational/demonstration mapping over CloudGuard's 15 rules, not complete organizational audit coverage.

---

## Future Scope

- Read-only cloud connector adapters (AWS STS AssumeRole, Azure Service Principal, GCP Read-Only IAM) behind the existing service interfaces.
- Expanded rule packs across Kubernetes/EKS, RDS, KMS, VPC Flow Logs, and CloudTrail multi-region enforcement.
- Multi-worker persistent session/revocation store (Redis) and `HttpOnly` cookie transport for production hardening.
- Multi-user RBAC workflows (Read-Only Auditor vs. Security Administrator approval segregation).
- Automated remediation dry-run diffs and Infrastructure-as-Code (Terraform/CloudFormation) patch suggestions.

---

## Repository Structure

```text
CloudGuard/
├── backend/
│   ├── app/
│   │   ├── api/                 # Dependencies, router, and 13 REST route modules
│   │   ├── core/                # Config, PBKDF2/JWT security, rate limiting
│   │   ├── database/            # SQLAlchemy engine/session setup
│   │   ├── models/              # ORM models (10 SQLite domain tables)
│   │   ├── schemas/             # Pydantic request/response contracts
│   │   └── services/            # Assessment, risk, compliance, remediation, audit, monitoring
│   ├── migrations/              # Alembic migrations (4 revisions)
│   ├── tests/                   # 9 automated unittest modules (57 tests)
│   ├── .env.example             # Safe environment variable template (no real secrets)
│   ├── requirements.txt
│   └── seed.py                  # Deterministic local demo seeding script
│
├── frontend/
│   ├── src/
│   │   ├── components/          # UI primitives, Three.js 3D hero, findings & resource dialogs
│   │   ├── context/             # ThemeProvider & PreferencesContext
│   │   ├── pages/               # 12 public and lazy-loaded authenticated pages
│   │   ├── services/            # Typed fetch API client & auth storage helpers
│   │   └── styles/              # Light/Dark CSS tokens & print media stylesheets
│   ├── package.json
│   └── vite.config.ts
│
├── docs/
│   ├── architecture/            # Baseline architecture & UI/3D design evolution reports
│   ├── images/                  # 11 verified application screenshots
│   ├── reports/                 # Phase P1–P10 engineering implementation reports
│   └── testing/                 # Read-only security audits & P9 final regression report
│
├── .gitignore                   # Excludes .env*, *.db, node_modules, .venv, frontend/dist
└── README.md
```

---

## Documentation & Implementation Reports

All phase audits, architecture records, and verification reports are preserved inside `docs/`:

### Testing & Security Audits (`docs/testing/`)
- [Final Application Regression Audit Report (P9)](docs/testing/CLOUDGUARD_P9_FINAL_APPLICATION_REGRESSION_AUDIT_REPORT.md)
- [Authentication Hardening Read-Only Audit (P8.3.3)](docs/testing/CLOUDGUARD_P8_3_3_AUTH_HARDENING_READ_ONLY_AUDIT.md)
- [Authentication & Audit Trail Read-Only Audit (P8.3)](docs/testing/CLOUDGUARD_P8_3_AUTHENTICATION_AUDIT_READ_ONLY_REPORT.md)
- [Observability & Monitoring Read-Only Audit (P8)](docs/testing/CLOUDGUARD_P8_OBSERVABILITY_READ_ONLY_AUDIT.md)
- [Complete Application Audit (V5)](docs/testing/CLOUDGUARD_COMPLETE_APPLICATION_AUDIT.md)

### Implementation Reports (`docs/reports/`)
- [P10 Final Cleanup & Presentation Readiness](docs/reports/CLOUDGUARD_P10_CLEANUP_IMPLEMENTATION_REPORT.md)
- [P8.3.3 Authentication Hardening (G1–G6)](docs/reports/CLOUDGUARD_P8_3_3_AUTH_HARDENING_IMPLEMENTATION_REPORT.md)
- [P8.3.2 Authentication Actor Attribution Fix](docs/reports/CLOUDGUARD_P8_3_2_AUTH_ACTOR_ATTRIBUTION_FIX_REPORT.md)
- [P8.3.2 Frontend Audit Logs & Notifications](docs/reports/CLOUDGUARD_P8_3_2_FRONTEND_AUDIT_NOTIFICATIONS_REPORT.md)
- [P8.3.1 Backend Authentication Auditing](docs/reports/CLOUDGUARD_P8_3_1_BACKEND_AUTH_AUDITING_REPORT.md)
- [P8.2 Frontend Security Observability](docs/reports/CLOUDGUARD_P8_2_FRONTEND_OBSERVABILITY_REPORT.md)
- [P8.1 Backend Security Observability](docs/reports/CLOUDGUARD_P8_1_BACKEND_OBSERVABILITY_REPORT.md)
- [P7 Remediation Consistency Fix](docs/reports/CLOUDGUARD_P7_REMEDIATION_CONSISTENCY_FIX_REPORT.md)
- [P7 Intelligent Remediation Guidance](docs/reports/CLOUDGUARD_P7_REMEDIATION_GUIDANCE_REPORT.md)
- [P6 Compliance Assessment](docs/reports/CLOUDGUARD_P6_COMPLIANCE_ASSESSMENT_REPORT.md)
- [P4 Simulated Configuration Editor](docs/reports/CLOUDGUARD_P4_SIMULATED_CONFIGURATION_EDITOR_REPORT.md)
- [P4 Security Assessment Engine](docs/reports/CLOUDGUARD_P4_ASSESSMENT_ENGINE_REPORT.md)
- [P3 PDF Export Layout Fix](docs/reports/CLOUDGUARD_P3_PDF_EXPORT_FIX_REPORT.md)
- [P3 Existing Module Completion](docs/reports/CLOUDGUARD_P3_MODULE_COMPLETION_REPORT.md)
- [P2 Backend Authentication & Authorization](docs/reports/CLOUDGUARD_P2_AUTHENTICATION_SECURITY_REPORT.md)
- [P1 CORS Configuration Fix](docs/reports/CLOUDGUARD_P1_CORS_FIX_REPORT.md)
- [Phase 1 Foundation Completion](docs/reports/PHASE_1_COMPLETION.md)

### Architecture & UI/3D Design Records (`docs/architecture/`)
- [System Architecture Overview](docs/architecture/architecture.md)
- [V5 Real 3D Hero Visualization (R3F / Three.js)](docs/architecture/CLOUDGUARD_V5_3D_ANIMATION_REPORT.md)
- [V4 Enterprise Light/Dark Theme System](docs/architecture/CLOUDGUARD_V4_COMPLETION_REPORT.md)
- [V3 Brand Identity & Redesign](docs/architecture/CLOUDGUARD_V3_DESIGN_REPORT.md)
- [Premium PDF Security Report Redesign](docs/architecture/CLOUDGUARD_PREMIUM_REPORT_REDESIGN.md)
- [Brand V2 Report](docs/architecture/CLOUDGUARD_BRAND_V2_REPORT.md) & [Initial Brand Redesign](docs/architecture/BRAND_REDESIGN_COMPLETION.md)

---

## Academic Context & Author

- **Academic Context:** Engineered as a full-stack cybersecurity engineering capstone project for the **Master of Computer Applications (MCA)** program at **Chanakya University, Bengaluru**.
- **Author:** **Baire Gowda**
- **GitHub Repository:** [CloudGuard-Intelligent-Cloud-Security-Management-System](https://github.com/bairegowda1003/CloudGuard-Intelligent-Cloud-Security-Management-System)
- **GitHub Profile:** [github.com/bairegowda1003](https://github.com/bairegowda1003)
- **Portfolio:** [bairegowda1003-portfolio.netlify.app](https://bairegowda1003-portfolio.netlify.app)

### License & Usage Note
No open-source license file has been added to this repository; reuse, redistribution, or modification rights are not granted by default without explicit permission from the author. The repository is shared for academic evaluation, portfolio review, and technical interview inspection.
