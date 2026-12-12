# CLOUDGUARD – COMPLETE APPLICATION AUDIT (V5)

**Audit Date:** 2026-12-12  
**Project:** CloudGuard – Intelligent Cloud Security Management System  
**Workspace:** `C:\Users\BAIRE GOWDA\Downloads\CLOUDGUARD`  
**Audit Scope:** Read-only inspection and live verification across Frontend (V5), Backend APIs, SQLite Database, Cloud Security Logic, Security Posture, and Three.js 3D Visualization. Zero source files or database records were modified.

---

## 1. Project Overview

CloudGuard is a Phase 1 + V5 enterprise cloud security posture management (CSPM) demonstration platform built with:

- **Frontend:** React `18.3.1`, TypeScript `5.7.2`, Vite `6.0.5` (running at `http://127.0.0.1:5180`), Tailwind CSS `3.4.17`, Recharts `2.15.0`, Motion `11.15.0`, Three.js + `@react-three/fiber` (`^8.17.10`) + `@react-three/drei` (`^9.120.4`).
- **Backend:** Python `3.12.4`, FastAPI `0.115.6`, SQLAlchemy `2.0.36`, Pydantic `2.10.4`, Uvicorn `0.34.0` (running at `http://127.0.0.1:8000`).
- **Database:** SQLite (`backend/cloudguard.db`) managed via Alembic `1.14.0` migrations.
- **Operating Mode:** `LOCAL_SIMULATION` with `NOT_CONFIGURED` cloud connection (no live AWS/Azure/GCP scanning or credentials).

---

## 2. Testing Environment

- **OS:** Windows 11
- **Frontend Server:** Vite dev server on `http://127.0.0.1:5180` (`strictPort: true`, `/api` proxied to `127.0.0.1:8000`)
- **Backend Server:** Uvicorn ASGI server on `http://127.0.0.1:8000`
- **Browser Testing:** Headless Google Chrome (`--headless=new`) with CDP automation across `1920x1080`, `1366x768`, and `390x844` mobile viewports, ANGLE/SwiftShader WebGL, `--disable-webgl` fallback testing, and `prefers-reduced-motion: reduce` emulation
- **API & DB Testing:** Python `urllib.request` HTTP test suite against `127.0.0.1:8000` and read-only SQLite URI connection (`mode=ro`) against `backend/cloudguard.db`

---

## 3. Pages Tested (Phase 1)

| # | Page | Route | Status | Observed Verification Details |
| --- | --- | --- | --- | --- |
| 1 | Welcome Page | `/`, `/welcome` | **PASS** | Renders headline, navigation (`CloudGuard`, `Overview`, `Capabilities`, `How it works`, `Sign in`, `Enter Console`), 3 workflow steps, Local Simulation notice, Light/Dark theme toggle, and 3D `<canvas>`. Zero overflow (`1920x1080`, `1366x768`, `390x844`). |
| 2 | Login Page | `/login` | **PASS** | Password visibility toggle (`password -> text -> password`), invalid credential alert (`401`), `Reset demo creds`, valid login redirect to `/dashboard`, and secondary demo credentials footnote all verified. |
| 3 | Dashboard | `/dashboard` | **PASS** | Displays welcome banner (`Aarav Nair (Demo Admin)`), 4 KPI cards (`14`, `11`, `3`, `48.2%`), 3 Recharts charts (`Security Posture Trend`, `Findings by Severity`, `Resource Distribution`), clickable `Recent Security Findings` rows opening `FindingDetailDialog`, notifications dropdown, and global search. |
| 4 | Cloud Resources | `/resources` | **PASS** | Displays `14` simulated resources; category tab filter (`S3 Buckets` → `3` rows) and `Inspect` modal (`cg-sim-customer-exports-s3`) verified. |
| 5 | Security Findings | `/findings` | **PASS** | Displays `12` seeded findings; severity filter (`CRITICAL` → `3` rows) and `View` modal (`Publicly accessible S3 bucket`) verified. |
| 6 | Scan History | `/scans` | **PARTIAL** | Displays `4` seeded scan runs; `Scan Now (Phase 2)` opens expected Phase 2 placeholder modal. Live scan execution is deferred to Phase 2. |
| 7 | Remediation Centre | `/remediation` | **PARTIAL** | Displays `5` seeded preview records; `Approve Preview` updates UI state locally (`Preview updated locally to APPROVED`), but decisions are not persisted to SQLite or `audit_logs`. |
| 8 | Reports | `/reports` | **PARTIAL** | Renders 4 report preview cards backed by live summary counts and opens Phase 2 export modal; PDF/CSV file generation is deferred to Phase 2. |
| 9 | Audit Logs | `/audit-logs` | **PASS** | Displays `7` seeded audit log rows; entity type filter (`SCAN_RUN` → `1` row) verified. |
| 10 | Settings | `/settings` | **PARTIAL** | Displays `Cloud connection: Not configured`, `Environment: Local Simulation`, DB status (`Connected`), `Application Settings` list, and synchronised `Appearance` theme selector (`Light`/`Dark`/`System`). Local UI preference checkboxes (`Display Simulation Context Badges`, `Compact Table Density`) do not persist across reload or alter table density yet. |

**Cross-Cutting Frontend Checks:**
- **Theme Switching & Persistence:** **PASS** — Tested switching between Light (`#F3F6FA`/`#FFFFFF`) and Dark (`#0B1220`/`#152238`), verified persistence across `Page.reload()`, and confirmed real-time sync between `TopHeader` toggle and `Settings → Appearance`.
- **Sidebar Collapse/Expand:** **PASS** — Verified sidebar width transitions cleanly from `256px` to `72px` (`Collapse sidebar` / `Expand sidebar`).
- **Browser Console Errors / JS Exceptions:** **PASS** — `0` console errors and `0` uncaught JS exceptions across all 10 pages.

---

## 4. API Endpoints Tested (Phase 2)

| Method & Endpoint | Status | HTTP Code(s) Observed | Notes |
| --- | --- | --- | --- |
| `GET /api/health` | **PASS** | `200` | Reports `healthy`, `LOCAL_SIMULATION`, `NOT_CONFIGURED`, `database_connected: true`. |
| `POST /api/auth/demo-login` | **PASS** | `200`, `401`, `422` | Valid demo credentials return user object (`200`); invalid password returns `401`; missing field returns `422` Pydantic validation error. |
| `GET /api/dashboard/summary` | **PASS** | `200` | Returns live SQLite counts (`total_resources: 14`, `open_findings: 11`, `critical_findings: 3`, `security_score: 48.2`). |
| `GET /api/dashboard/analytics` | **PASS** | `200` | Returns severity counts summing to `11`, 4 risk trend snapshots, 5 resource groups, 6 recent findings, and 8 activity items. |
| `GET /api/resources` | **PASS** | `200`, `422` | Returns `total=14`; filtered `resource_type=S3_BUCKET&security_status=MISCONFIGURED` returns `total=2`; `page=0` & `page_size=500` return `422`. SQLi probe (`' OR 1=1 --`) safely parameterized (`total=0`). |
| `GET /api/resources/{id}` | **PASS** | `200`, `404` | Valid ID `1` returns detail + parsed JSON config + findings; ID `99999` returns `404`. |
| `GET /api/findings` | **PASS** | `200` | Returns `total=12`; filtered `severity=CRITICAL&status=OPEN` returns `total=2`; SQLi probe safely parameterized (`total=0`). |
| `GET /api/findings/{id}` | **PASS** | `200`, `404` | Valid ID `1` returns detail + evidence + scan name + remediation links; ID `99999` returns `404`. |
| `GET /api/scans` | **PASS** | `200` | Returns `total=4` historical scan runs. |
| `GET /api/remediations` | **PASS** | `200` | Returns `total=5` remediation preview actions. |
| `GET /api/audit-logs` | **PASS** | `200` | Returns `total=7` audit events. |
| `GET /api/settings` | **PASS** | `200` | Returns environment flags, 1 cloud account, and 8 `application_settings` rows. |
| `OPTIONS` CORS Preflight | **FAIL** | `400` (`5180`), `200` (`5173`) | `CORS_ORIGINS` in `backend/app/core/config.py` includes ports `5173`/`3000` but omits `http://127.0.0.1:5180` and `http://localhost:5180`. Works in dev only via Vite same-origin proxy. |

---

## 5. Database Verification (Phase 3)

Read-only inspection of `backend/cloudguard.db`:

| Table | Rows | Primary Key | Foreign Keys | Indexes | Status |
| --- | --- | --- | --- | --- | --- |
| `alembic_version` | `1` | `version_num` | `—` | `1` | **PASS** |
| `users` | `1` | `id` | `—` | `1` | **PASS** |
| `cloud_accounts` | `1` | `id` | `—` | `2` | **PASS** |
| `cloud_resources` | `14` | `id` | `cloud_account_id → cloud_accounts.id` | `7` | **PASS** |
| `scan_runs` | `4` | `id` | `cloud_account_id → cloud_accounts.id` | `4` | **PASS** |
| `security_findings` | `12` | `id` | `scan_run_id → scan_runs.id`, `resource_id → cloud_resources.id` | `7` | **PASS** |
| `remediation_actions` | `5` | `id` | `finding_id → security_findings.id`, `approved_by → users.id` | `4` | **PASS** |
| `audit_logs` | `7` | `id` | `user_id → users.id` | `4` | **PASS** |
| `application_settings` | `8` | `id` | `—` | `1` | **PASS** |

- **Referential Integrity (`PRAGMA foreign_key_check`):** **PASS** (`0` violations).
- **Write/CRUD Endpoints:** **NOT IMPLEMENTED (Phase 1 Read-Only Scope)** — No `POST`/`PATCH`/`DELETE` endpoints exist for resources, findings, scans, remediations, or settings beyond `POST /api/auth/demo-login`.

---

## 6. Cloud Security Module Verification (Phase 4)

- **Resource Inventory:** **PASS (Simulated)** — 14 resources across all 5 categories (`S3_BUCKET`: 3, `IAM_USER`: 3, `IAM_POLICY`: 2, `EC2_INSTANCE`: 3, `SECURITY_GROUP`: 3), clearly labelled simulated.
- **Severity Handling & Counts:** **PASS** — `security_findings` contains `CRITICAL: 3`, `HIGH: 4`, `MEDIUM: 3`, `LOW: 2` (`12` total: `9 OPEN`, `2 IN_PROGRESS`, `1 RESOLVED`). Dashboard KPI `Security Findings` (`11`) and `Findings by Severity` donut (`11` active findings: `3C / 4H / 3M / 1L`) match `100%`.
- **Nuance Noted:** `Security Findings` page displays `12` total rows (`All Statuses` includes the `1` `RESOLVED` item `CG-SIM-012`), and the latest scan snapshot (`SIM-FULL-POSTURE-004`) records `total_findings: 12`.
- **Scan, Remediation & Reporting Engines:** **PARTIAL (Phase 1 Foundation Only)** — Seeded historical records and UI workflows are present and clearly marked as Phase 2 placeholders; live AWS discovery/remediation does not exist yet.

---

## 7. Security Review Findings (Phase 5)

| Control Area | Status | Findings & Risk Level |
| --- | --- | --- |
| Password Handling | **PASS** | Seeded user password hashed with `pbkdf2_sha256` + 16-byte random salt (`120,000` iterations) and verified via `hmac.compare_digest`. No plaintext passwords in SQLite. |
| Authentication Implementation | **PARTIAL** | **High Risk for Production (Expected Phase 1 Demo):** `POST /api/auth/demo-login` returns user info without issuing a signed JWT or HttpOnly session cookie; frontend stores user object in `localStorage`/`sessionStorage`, which is client-spoofable. |
| API Access Protection | **FAIL (for Prod)** | **High Risk for Production:** All data routes (`/api/dashboard/*`, `/api/resources*`, `/api/findings*`, `/api/scans`, `/api/remediations`, `/api/audit-logs`, `/api/settings`) lack authentication/authorization middleware (`Depends(get_current_user)`). |
| Demo Credentials Exposure | **PARTIAL** | **Medium Risk for Production:** `LoginPage.tsx` pre-populates `admin@cloudguard.local` / `CloudGuard@Demo1` and shows them in the footer. Acceptable for local demonstration only. |
| Input Validation | **PASS** | FastAPI + Pydantic enforce query constraints (`ge=1`, `le=100` on pagination -> `422`) and request schema validation (`422`). |
| SQL Injection Prevention | **PASS** | All queries use SQLAlchemy ORM parameterized bindings; tested SQLi strings (`' OR 1=1 --`, `'; DROP TABLE users; --`) returned safe empty results (`200`). |
| CORS Configuration | **FAIL** | **Medium Risk:** `CORS_ORIGINS` (`5173`, `3000`) does not include `http://127.0.0.1:5180` or `http://localhost:5180`, and `allow_methods=["*"]` / `allow_headers=["*"]` are overly broad. |
| Sensitive Info Exposure | **PASS** | Zero AWS keys or secrets stored in SQLite (`NOT_CONFIGURED`). `/api/docs` is enabled in dev (restrict in production). |
| Remediation Authorization & Audit Integrity | **PARTIAL** | No live remediation endpoints exist yet; UI preview actions do not persist to SQLite or emit new `audit_logs` records. |

---

## 8. 3D Visualization Verification (Phase 6 – `CloudGuardScene3D.tsx`)

| Check | Status | Observed Evidence |
| --- | --- | --- |
| Actual Three.js / R3F WebGL Rendering | **PASS** | `<canvas>` mounted inside `[aria-label*="Interactive 3D CloudGuard"]` at `600x470` (`1920x1080`) and `358x340` (`390x844` mobile). |
| Slow Continuous 3D Rotation | **PASS** | Multi-frame screenshots separated by 5 seconds in both Light and Dark modes produced distinct frame hashes; Y-axis rotation speed configured at `(2 * Math.PI) / 75` rad/s (~75s/rev). |
| Light & Dark Theme Adaptation | **PASS** | Palette switches smoothly between Light (`#E8EFF8` / `#315CF5` / `#20B8C9`) and Dark (`#1E2E47` / `#6685FF` / `#35C6D5`). |
| Mobile Performance Simplification | **PASS** | Renders `3` modules (`MOBILE_MODULES`) with `dpr={[1, 1.25]}` below `640px` (`5` modules, `dpr={[1, 1.5]}` on desktop) and zero horizontal overflow. |
| Reduced Motion Support | **PASS** | Under `prefers-reduced-motion: reduce`, `frameloop` switches to `"demand"` and 2-second-apart screenshot hashes matched identically (`True`). |
| WebGL Fallback | **PASS** | Tested Chrome with `--disable-webgl --disable-webgl2`; `canvasCount: 0` and SVG fallback (`[aria-label*="3D Cloud Infrastructure Engine"]`) rendered cleanly with zero crash. |
| Browser Console Errors | **PASS** | `0` console errors and `0` JS exceptions (2 minor Three.js deprecation warnings from `@react-three/fiber` v8 internals: `THREE.Clock` and `PCFSoftShadowMap`). |

---

## 9. Bugs Discovered

1. **CORS Origin Missing Port `5180` (`backend/app/core/config.py`):** `CORS_ORIGINS` lists `5173`/`3000` instead of `5180` (`OPTIONS` with `Origin: http://127.0.0.1:5180` returned `400`).
2. **Unauthenticated Backend Endpoints & Client-Side Session Trust:** Backend data routes have no token/session verification, and frontend auth relies on `localStorage`/`sessionStorage` JSON.
3. **Settings UI Preferences Non-Functional / Non-Persistent (`SettingsPage.tsx`):** `Display Simulation Context Badges` and `Compact Table Density` toggles only mutate local component state and do not persist or affect tables/badges across pages.
4. **Remediation Preview Decisions Ephemeral (`RemediationPage.tsx`):** Preview Approve/Reject actions reset on page reload and are not logged to `audit_logs`.
5. **Minor Three.js Deprecation Console Warnings:** `THREE.Clock` and `PCFSoftShadowMap` warnings emitted by R3F v8 with newer `three` release.

---

## 10. Recommended Fixes

1. Add `"http://localhost:5180"` and `"http://127.0.0.1:5180"` to `CORS_ORIGINS` in `backend/app/core/config.py`, and restrict `allow_methods` / `allow_headers` explicitly.
2. Before Phase 2 or production deployment, implement JWT/HttpOnly cookie issuance in `/api/auth/*` and enforce `Depends(get_current_user)` + RBAC checks on all `/api/*` data and mutation endpoints.
3. Remove pre-populated credentials and credential hints from `LoginPage.tsx` before any non-local deployment.
4. Either persist `Display Simulation Context Badges` and `Compact Table Density` (via `localStorage` or backend settings) and wire them to table/badge components, or clearly mark them as non-persisted Phase 1 UI controls.
5. Add pagination UI controls to `ResourcesPage`, `FindingsPage`, `ScanHistoryPage`, and `AuditLogsPage` ahead of Phase 2 larger datasets.

---

## 11. Features Incomplete (Reserved for Phase 2)

- Live AWS account onboarding (STS/IAM role integration)
- Automated S3, IAM, EC2, and Security Group scanning engine (`Scan Now`)
- Persistent administrator-approved remediation execution & automated audit logging
- Downloadable PDF/CSV report generation (`ReportsPage`)
- Production authentication, RBAC, and CloudTrail ingestion

---

## 12. Overall Project Readiness

- **Phase 1 + V5 Demonstration Readiness:** **PASS (Ready for MCA Phase 1 Evaluation & Phase 2 Kickoff)** — Visually cohesive Light/Dark enterprise UI, genuine WebGL 3D hero visualization, consistent SQLite-backed APIs, zero console errors, and clean project isolation.
- **Production / Live Cloud Readiness:** **FAIL (Not Production-Ready — Expected at Phase 1)** — Requires real API authentication, CORS port update, persistent remediation/scan workflows, and Phase 2 AWS connectors.

---

## Prioritized Fix List Before Final Submission

1. **P1 (High — Security/Config):** Update `CORS_ORIGINS` in `backend/app/core/config.py` to include `http://127.0.0.1:5180` and `http://localhost:5180` (so direct API calls outside Vite's proxy succeed).
2. **P2 (High — Pre-Phase 2 Auth):** Add token/session verification (`Depends(get_current_user)`) to backend routes and remove client-only session trust + hardcoded demo credential hints when transitioning to Phase 2.
3. **P3 (Medium — UX Consistency):** Wire or persist the two UI preference toggles in `SettingsPage.tsx` (`Display Simulation Context Badges`, `Compact Table Density`) so they take effect across pages, and persist Remediation preview status or clearly display a reset-on-refresh note.
4. **P4 (Low — Polish/Build):** Add frontend pagination controls for resource/finding/audit tables and optionally configure `manualChunks` in `vite.config.ts` to suppress the Vite >500 kB chunk-size warning.
