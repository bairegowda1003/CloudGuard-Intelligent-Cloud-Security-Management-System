# CloudGuard – Technical Reference & Documentation Index

This document houses CloudGuard's complete technical reference, architecture details, rule catalog, API specification, database schema, verification commands, and links to all **29 preserved implementation, architecture, and audit reports** inside `docs/`.

> [!IMPORTANT]
> CloudGuard operates strictly in **`LOCAL_SIMULATION`** mode (`CLOUD_CONNECTION_STATUS=NOT_CONFIGURED`) backed by local SQLite (`backend/cloudguard.db`). It does not connect to live AWS, Azure, or GCP accounts, perform real cloud remediation, provide official compliance certification, or use ML models for risk prediction.

---

## Quick Navigation

- [System Architecture Details](#system-architecture-details)
- [15 Security Detection Rules](#15-security-detection-rules)
- [Risk Scoring & Prioritization Model](#risk-scoring--prioritization-model)
- [Compliance Assessment Frameworks](#compliance-assessment-frameworks)
- [Remediation Guidance & Workflow](#remediation-guidance--workflow)
- [Observability, Audit Trail & Auth Hardening](#observability-audit-trail--auth-hardening)
- [API Reference (31 Endpoints)](#api-reference-31-endpoints)
- [Database Design Overview (10 Domain Tables)](#database-design-overview-10-domain-tables)
- [Environment Configuration Reference](#environment-configuration-reference)
- [Testing & Reproducible Verification Commands](#testing--reproducible-verification-commands)
- [Complete Index of Reports (`docs/`)](#complete-index-of-reports-docs)

---

## System Architecture Details

CloudGuard separates a React + TypeScript SPA (`frontend/`, port `5180`) from a layered FastAPI backend (`backend/`, port `8000`) and SQLite database (`backend/cloudguard.db`, managed via 4 Alembic migrations):

1. **Frontend Layer:** 12 page modules (including `React.lazy` code-split authenticated routes), Three.js / React Three Fiber 3D entry scene (`CloudGuardScene3D`) with continuous SVG pre-mount fallback, Recharts analytics dashboards, Light/Dark theme synchronization, and Print-to-PDF / CSV report exports.
2. **Backend Middleware Pipeline:** `SecurityHeadersMiddleware` (`nosniff`, `DENY`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control: no-store` on `/api/auth/*`) -> `CORSMiddleware` (`127.0.0.1:5180`, `localhost:5180`) -> `AuthRequestSizeLimitMiddleware` (`16 KB` limit returning `413`).
3. **Domain Services (`backend/app/services/`):** `assessment_service.py`, `risk_scoring_service.py`, `compliance_service.py`, `remediation_guidance_service.py`, `observability_service.py`, `audit_service.py`, and `dashboard_service.py`.

See [architecture/architecture.md](architecture/architecture.md) for the original Phase 1 foundation architecture baseline.

---

## 15 Security Detection Rules

`backend/app/services/assessment_service.py` normalizes resource JSON configs (`CloudResource.configuration_json`) and evaluates all applicable rules across `S3_BUCKET`, `IAM_USER`, `IAM_POLICY`, `EC2_INSTANCE`, and `SECURITY_GROUP`:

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

When a simulated resource configuration (such as `cg-sim-customer-exports-s3`) is updated via `POST /api/resources/{resource_id}/configuration`, subsequent assessments evaluate the persisted JSON, record lifecycle events in `scan_finding_events`, update `scan_rule_results`, and automatically resolve remediated findings while preserving historical detection evidence.

---

## Risk Scoring & Prioritization Model

All scoring logic is centralized in `backend/app/services/risk_scoring_service.py`:

| Metric | Scale | Calculation Summary |
| :--- | :--- | :--- |
| **Finding Risk Score** | `0 – 10` | Starts from deterministic base rule score (`0.5–10.0`) and applies bounded contextual adjustments for **Environment Criticality** (`+0.5` Production Simulated / `-0.4` Staging-Development-Sandbox), **Direct Public Exposure** (`+0.5`), and **Privilege / Credential Blast Radius** (`+0.2` to `+0.4`). |
| **Resource Risk Index** | `0 – 100` | Aggregates open findings on each simulated resource into a `risk_score` and risk grade (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `NONE`), prioritizing `ENGINE` findings over `SEEDED` demo records. |
| **Security Posture** | `0 – 100%` | Computes environment posture from active assessment evaluations while separating baseline `SEEDED` demo data. |

Triage priority tiers (`P1` Critical, `P2` High, `P3` Medium, `P4` Low) drive Findings sorting, active monitoring alerts, and Remediation prioritization.

---

## Compliance Assessment Frameworks

`backend/app/services/compliance_service.py` maps CloudGuard's 15 rules to **partial, simulated control subsets** from persisted `scan_rule_results`:

| Framework Code | Framework Name | Coverage Scope | Controls Mapped (Simulated Subset) |
| :--- | :--- | :--- | :--- |
| `CIS_AWS` | CIS AWS Foundations Benchmark | Simulated Subset (`v1.5 Alignment`) | `12` controls |
| `AWS_FSBP` | AWS Foundational Security Best Practices | Simulated Subset | `13` controls |
| `NIST_CSF` | NIST Cybersecurity Framework | Simulated Subset (`v1.1 Categories`) | `10` controls |

- **Integrity Rules:** `NOT_ASSESSED` controls are never counted as `PASS`; `SEEDED` findings are excluded from compliance scores; all views display explicit `Partial · Simulated` disclaimers.

---

## Remediation Guidance & Workflow

`backend/app/services/remediation_guidance_service.py` pairs every rule (`IAM-001`..`LOG-001`) with *Why It Matters*, security impact, numbered fix steps, live *Before vs. After* configuration diffs (`Not Available` / `Not Assessed` for missing/unsupported attributes), and operational warnings:
- `POST /api/remediations/propose` returns `409 Conflict` for duplicate `PENDING` proposals or findings already marked `RESOLVED` / `ACCEPTED_RISK`.
- Historical proposals whose linked findings were resolved via configuration updates (e.g., `REM-007` linked to resolved `CG-ENG-STO-001-001`) remain preserved for audit traceability while UI approval/apply controls are disabled.
- `APPROVE`, `REJECT`, and `SIMULATED_APPLIED` update only local SQLite workflow state and audit logs.

---

## Observability, Audit Trail & Auth Hardening

- **Security Monitoring (`observability_service.py`):** Correlates `AuditLog`, `ScanFindingEvent`, and `ScanRun` feeds (`GET /api/monitoring/events`, optional `RE_DETECTED`), surfaces active P1/Critical alerts (`GET /api/monitoring/alerts` + TopHeader bell), tracks historical posture/risk/compliance trends (`GET /api/monitoring/overview`), and renders per-resource timelines (`GET /api/resources/{id}/timeline`).
- **Authentication Hardening:** Constant-time PBKDF2-HMAC-SHA256 verification (dummy hash execution on unknown/inactive accounts), HS256 JWTs with `jti` revocation on logout, bounded sliding-window login throttling (`429` + `Retry-After`), `16 KB` auth request body limit (`413`), secret/JWT redaction before persistence and on read, coalesced `401` logging (`30s` bounded cache), and `Unauthenticated Client` normalization on failed logins.

---

## API Reference (31 Endpoints)

All endpoints except `/api/health`, `/api/auth/demo-login`, and optional API documentation (`/api/docs`, `/api/openapi.json` controlled by `ENABLE_API_DOCS`) enforce Bearer JWT authentication (`Depends(get_current_user)`).

| Group | Method & Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| **System** | `GET /api/health` | Public | Liveness, `version` (`1.0.0`), `environment_mode`, DB connectivity |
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
| | `POST /api/remediations/{remediation_id}/apply-simulation` | JWT | Records `SIMULATED_APPLIED` state locally |
| **Monitoring** | `GET /api/monitoring/overview` | JWT | Telemetry, alert count, historical posture & compliance trends |
| | `GET /api/monitoring/events` | JWT | Categorized security event feed |
| | `GET /api/monitoring/alerts` | JWT | Active alert queue powering topbar notifications |
| **Audit / Reports** | `GET /api/reports/overview` | JWT | Compiled live SQLite report + compliance payload |
| | `GET /api/audit-logs` | JWT | Filterable, secret-redacted audit trail |
| **Settings** | `GET /api/settings` | JWT | System metadata, preferences, simulated accounts, read-only settings |
| | `POST /api/settings/preferences` | JWT | Persists `display_simulation_badges` and `compact_table_density` |

---

## Database Design Overview (10 Domain Tables)

`backend/cloudguard.db` is managed via 4 Alembic revisions (`b7bc5b8572f2` head) across `10` domain tables (`users`, `cloud_accounts`, `cloud_resources`, `scan_runs`, `security_findings`, `scan_finding_events`, `scan_rule_results`, `remediation_actions`, `audit_logs`, `application_settings`) plus `alembic_version`.

---

## Environment Configuration Reference

Settings in `backend/app/core/config.py`:

| Variable | Verified Default | Description |
| :--- | :--- | :--- |
| `JWT_SECRET_KEY` | Ephemeral CSPRNG fallback (`48` bytes URL-safe) | HMAC signing key; must be >= 32 chars and never `replace-with-*`. |
| `JWT_ALGORITHM` | `"HS256"` | Allowed algorithms: `HS256`, `HS384`, `HS512`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime in minutes (`1–1440`). |
| `AUTH_RATE_LIMIT_MAX_ATTEMPTS` | `5` | Maximum failed login attempts per sliding window. |
| `AUTH_RATE_LIMIT_WINDOW_SECONDS` | `60` | Sliding-window duration (seconds) for `429` throttling. |
| `AUTH_MAX_REQUEST_BODY_BYTES` | `16384` | Maximum allowed payload size (16 KB) on `/api/auth/*` (`413`). |
| `ENABLE_API_DOCS` | `True` | Serves `/api/docs` & `/api/openapi.json` when `True`; disables both (`404`) when `False`. |
| `CORS_ORIGINS` | `["http://127.0.0.1:5180", "http://localhost:5180"]` | Explicit development origin allowlist. |

---

## Testing & Reproducible Verification Commands

Run all automated verification checks in Windows PowerShell:

```powershell
# Backend automated test suite (57 tests on isolated in-memory SQLite databases)
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Frontend TypeScript check & production Vite build
cd ..\frontend
npm run typecheck
npm run build
```

- **P9 Regression Audit Summary:** `56/56` backend tests passed, `13/13` browser modules passed (`0` console/page/HTTP errors), CSV & 3-page Print-to-PDF verified, `390px` mobile views passed with zero horizontal overflow, live JWT logout revocation verified (`401`), SQLite `PRAGMA integrity_check` = `ok`, `PRAGMA foreign_key_check` = `0` violations.
- **P10 Cleanup Verification Summary:** Expanded backend tests to `57/57` (`ENABLE_API_DOCS` toggle test), verified `React.lazy` route splitting (`index` bundle reduced from `1,122.47 kB` to `456.46 kB` minified), and re-verified all `13` modules live in headless Chrome.

---

## Complete Index of Reports (`docs/`)

### Testing & Security Audits (`docs/testing/`)
- [Final Application Regression Audit Report (P9)](testing/CLOUDGUARD_P9_FINAL_APPLICATION_REGRESSION_AUDIT_REPORT.md)
- [Authentication Hardening Read-Only Audit (P8.3.3)](testing/CLOUDGUARD_P8_3_3_AUTH_HARDENING_READ_ONLY_AUDIT.md)
- [Authentication & Audit Trail Read-Only Audit (P8.3)](testing/CLOUDGUARD_P8_3_AUTHENTICATION_AUDIT_READ_ONLY_REPORT.md)
- [Observability & Monitoring Read-Only Audit (P8)](testing/CLOUDGUARD_P8_OBSERVABILITY_READ_ONLY_AUDIT.md)
- [Complete Application Audit (V5)](testing/CLOUDGUARD_COMPLETE_APPLICATION_AUDIT.md)

### Implementation Reports (`docs/reports/`)
- [P10 Final Cleanup & Presentation Readiness](reports/CLOUDGUARD_P10_CLEANUP_IMPLEMENTATION_REPORT.md)
- [P8.3.3 Authentication Hardening (G1–G6)](reports/CLOUDGUARD_P8_3_3_AUTH_HARDENING_IMPLEMENTATION_REPORT.md)
- [P8.3.2 Authentication Actor Attribution Fix](reports/CLOUDGUARD_P8_3_2_AUTH_ACTOR_ATTRIBUTION_FIX_REPORT.md)
- [P8.3.2 Frontend Audit Logs & Notifications](reports/CLOUDGUARD_P8_3_2_FRONTEND_AUDIT_NOTIFICATIONS_REPORT.md)
- [P8.3.1 Backend Authentication Auditing](reports/CLOUDGUARD_P8_3_1_BACKEND_AUTH_AUDITING_REPORT.md)
- [P8.2 Frontend Security Observability](reports/CLOUDGUARD_P8_2_FRONTEND_OBSERVABILITY_REPORT.md)
- [P8.1 Backend Security Observability](reports/CLOUDGUARD_P8_1_BACKEND_OBSERVABILITY_REPORT.md)
- [P7 Remediation Consistency Fix](reports/CLOUDGUARD_P7_REMEDIATION_CONSISTENCY_FIX_REPORT.md)
- [P7 Intelligent Remediation Guidance](reports/CLOUDGUARD_P7_REMEDIATION_GUIDANCE_REPORT.md)
- [P6 Compliance Assessment](reports/CLOUDGUARD_P6_COMPLIANCE_ASSESSMENT_REPORT.md)
- [P4 Simulated Configuration Editor](reports/CLOUDGUARD_P4_SIMULATED_CONFIGURATION_EDITOR_REPORT.md)
- [P4 Security Assessment Engine](reports/CLOUDGUARD_P4_ASSESSMENT_ENGINE_REPORT.md)
- [P3 PDF Export Layout Fix](reports/CLOUDGUARD_P3_PDF_EXPORT_FIX_REPORT.md)
- [P3 Existing Module Completion](reports/CLOUDGUARD_P3_MODULE_COMPLETION_REPORT.md)
- [P2 Backend Authentication & Authorization](reports/CLOUDGUARD_P2_AUTHENTICATION_SECURITY_REPORT.md)
- [P1 CORS Configuration Fix](reports/CLOUDGUARD_P1_CORS_FIX_REPORT.md)
- [Phase 1 Foundation Completion](reports/PHASE_1_COMPLETION.md)

### Architecture & UI/3D Design Records (`docs/architecture/`)
- [System Architecture Overview](architecture/architecture.md)
- [V5 Real 3D Hero Visualization (R3F / Three.js)](architecture/CLOUDGUARD_V5_3D_ANIMATION_REPORT.md)
- [V4 Enterprise Light/Dark Theme System](architecture/CLOUDGUARD_V4_COMPLETION_REPORT.md)
- [V3 Brand Identity & Redesign](architecture/CLOUDGUARD_V3_DESIGN_REPORT.md)
- [Premium PDF Security Report Redesign](architecture/CLOUDGUARD_PREMIUM_REPORT_REDESIGN.md)
- [Brand V2 Report](architecture/CLOUDGUARD_BRAND_V2_REPORT.md)
- [Initial Brand Redesign](architecture/BRAND_REDESIGN_COMPLETION.md)
