# CloudGuard – Intelligent Cloud Security Management System

[![Version](https://img.shields.io/badge/version-1.0.0-0f172a?style=flat-square)](reports/CLOUDGUARD_P10_CLEANUP_IMPLEMENTATION_REPORT.md)
[![Mode](https://img.shields.io/badge/mode-LOCAL__SIMULATION-0891b2?style=flat-square)](#project-scope-and-limitations)
[![Tests](https://img.shields.io/badge/backend%20tests-57%2F57%20passing-1d4ed8?style=flat-square)](architecture/TECHNICAL_REFERENCE.md#testing--reproducible-verification-commands)
[![Stack](https://img.shields.io/badge/stack-React%20%7C%20FastAPI%20%7C%20SQLite-1e293b?style=flat-square)](#technology-stack)

A full-stack Cloud Security Posture Management (CSPM) platform for evaluating cloud infrastructure configurations, prioritizing security exposure, and governing remediation workflows.

---

## Project Overview

CloudGuard addresses cloud configuration blind spots—public storage buckets, wildcard IAM privileges, exposed SSH/RDP ports, and unencrypted compute volumes—through deterministic rule evaluation and contextual risk scoring (`0–10` finding scores, `P1–P4` triage priorities, `0–100` resource risk indexes, and `0–100%` security posture). The current implementation runs entirely in **`LOCAL_SIMULATION`** mode against persisted SQLite configuration data (`backend/cloudguard.db`) without external cloud dependencies.

---

## Application Preview

| Welcome (3D Scene) | Security Dashboard | Security Findings |
| :---: | :---: | :---: |
| ![Welcome](screenshots/cloudguard-welcome.png) | ![Dashboard](screenshots/security-dashboard.png) | ![Findings](screenshots/security-findings.png) |

| Cloud Resources | Security Monitoring | All Screenshots |
| :---: | :---: | :---: |
| ![Resources](screenshots/cloud-resources.png) | ![Monitoring](screenshots/security-monitoring.png) | Browse all 11 views in [screenshots/](screenshots/) |

---

## Key Features

- Simulated cloud resource inventory across S3 Buckets, IAM Users/Policies, EC2 Instances, and Security Groups
- Deterministic 15-rule security assessment engine with automated detection, re-detection, and resolution tracking
- Prioritized security findings queue (`P1–P4` / `CRITICAL`–`LOW`) with `ENGINE` vs. `SEEDED` separation
- Contextual risk scoring (`0–10` per finding, `0–100` per resource, `0–100%` environment posture)
- Partial simulated compliance assessment across **CIS AWS**, **AWS FSBP**, and **NIST CSF**
- Structured remediation guidance (`Why It Matters`, before/after config diffs) with administrator approval workflows
- Unified security monitoring, active alert feed, and per-resource activity timelines
- Hardened HS256 JWT authentication (logout `jti` revocation, rate limiting) and credential-redacted audit logs
- Live SQLite security posture visualization, executive reports, and CSV / Print-to-PDF exports

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend & Visualization** | React 18, TypeScript, Vite 6, Tailwind CSS, Recharts, Three.js / React Three Fiber |
| **Backend & Security** | Python 3.12, FastAPI, Pydantic v2, PyJWT (`HS256`), PBKDF2-HMAC-SHA256 |
| **Database & Migrations** | SQLite (`cloudguard.db`), SQLAlchemy 2.0, Alembic |

---

## Architecture Overview

```mermaid
flowchart LR
    UI["React Frontend<br/>Vite :5180"] --> API["FastAPI REST API<br/>Uvicorn :8000"]
    API --> SVC["Security Services<br/>Assessment · Risk · Compliance · Audit"]
    SVC --> ORM["SQLAlchemy ORM<br/>Alembic Migrations"]
    ORM --> DB[("SQLite<br/>cloudguard.db")]
    style UI fill:#0f172a,stroke:#38bdf8,color:#f8fafc
    style API fill:#1e293b,stroke:#2563eb,color:#f8fafc
    style SVC fill:#0f172a,stroke:#06b6d4,color:#f8fafc
    style ORM fill:#1e293b,stroke:#2563eb,color:#f8fafc
    style DB fill:#082f49,stroke:#38bdf8,color:#f8fafc
```

See [System Architecture](architecture/architecture.md) and the [Technical Reference](architecture/TECHNICAL_REFERENCE.md) for API endpoints, rule definitions, and database schema details.

---

## Quick Start

1. Clone the repository:
   ```bash
   git clone https://github.com/bairegowda1003/CloudGuard-Intelligent-Cloud-Security-Management-System.git
   cd CloudGuard-Intelligent-Cloud-Security-Management-System
   ```
2. Follow the setup steps in the **[Complete Installation Guide](INSTALLATION.md)**.
3. Start the FastAPI backend (`127.0.0.1:8000`) and Vite frontend (`127.0.0.1:5180`) in two terminals.
4. Open `http://127.0.0.1:5180` in your browser and sign in with the local demo workspace.

---

## Project Documentation

- [Complete Installation Guide](INSTALLATION.md) — Two-terminal PowerShell setup, environment variables, demo access, and troubleshooting
- [Architecture Documentation](architecture/) — [System Architecture](architecture/architecture.md), [Technical Reference](architecture/TECHNICAL_REFERENCE.md), and UI/3D design docs
- [Implementation Reports](reports/) — Chronological engineering reports from Phase 1 through P10 (`17` reports)
- [Testing & Security Audits](testing/) — Read-only security audits and the [P9 Final Regression Audit](testing/CLOUDGUARD_P9_FINAL_APPLICATION_REGRESSION_AUDIT_REPORT.md) (`5` reports)
- [Application Screenshots](screenshots/) — All `11` verified CloudGuard `v1.0` interface screenshots

---

## Project Scope and Limitations

- **Simulation Environment:** Operates strictly in `LOCAL_SIMULATION` mode using structured JSON resource configurations stored locally in SQLite.
- **No Live Cloud Scanning:** Live AWS, Azure, and GCP API connectors are not enabled in this version.
- **Simulated Remediation:** Remediation approvals and simulated-apply actions update local workflow history and audit logs only.
- **Partial Compliance Reference:** Compliance mappings cover selected simulated rule subsets and do not constitute official compliance certification.

---

## Future Scope

- Read-only AWS and Azure cloud connectors (`STS AssumeRole` / Service Principal) behind existing service boundaries
- Live cloud configuration assessments and scheduled continuous infrastructure monitoring
- Expanded compliance control coverage across CIS, NIST, and Kubernetes/database benchmarks
- Multi-worker production deployment (Redis token revocation store, `HttpOnly` cookie transport, multi-user RBAC)

---

## Author

- **Baire Gowda** — MCA – Cybersecurity and Machine Learning, Chanakya University
- [GitHub Profile](https://github.com/bairegowda1003) · [Portfolio](https://bairegowda1003-portfolio.netlify.app) · *No open-source license file has been added; reuse requires author permission.*
