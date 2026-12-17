# CLOUDGUARD – P9 FINAL APPLICATION REGRESSION AUDIT REPORT

**Audit Date:** 2026-12-17  
**Environment:** `LOCAL_SIMULATION` (`http://127.0.0.1:5180` frontend, `http://127.0.0.1:8000` backend, SQLite `backend/cloudguard.db`)  
**Scope:** Strictly read-only regression audit across Phases P1–P8.3.3. Zero source files, schemas, or domain/seeded database records were modified.

---

## 1. Module-Wise Regression Test Results

| # | Module | Status | Evidence & Notes |
| --- | --- | --- | --- |
| 1 | **Welcome Page & 3D Visualization (`/welcome`)** | **PASS (with minor cold-load latency note)** | `CloudGuardScene3D` WebGL `<canvas>` mounted at `600x470` (`p9_01b_welcome_settled.png`), `Local Simulation Environment · No AWS Account Required` notice visible, no live AWS claim, 0 console/WebGL errors. Cold chunk load took ~5.3s (`p9_01_welcome.png` at 1.5s showed blank transition before WebGL mounted). |
| 2 | **Login, Authentication & Logout (`/login`)** | **PASS** | Password show/hide toggle verified, demo login redirects cleanly to `/dashboard`, logout redirects to `/login` and revokes the active JWT on backend (`401` on replay). |
| 3 | **Security Dashboard (`/dashboard`)** | **PASS** | Posture (`66.7%`), Engine findings (`12`), Critical/P1 (`3 / P1:4`), Resources (`14`: `6` compliant, `8` misconfigured), `11` Recharts SVGs rendered cleanly (`p9_02_dashboard.png`), `Local Simulation` / `NOT CONFIGURED` indicators visible. |
| 4 | **Cloud Resources & Details (`/resources`)** | **PASS (write persistence via `unittest`)** | `14` simulated resources displayed; `cg-sim-customer-exports-s3` modal renders config snapshot, opens S3 editor form (`#s3-access-logging`), cancels cleanly without mutating DB, and renders `17` **Resource Activity Timeline** events. Config persistence + reassessment resolution verified via `test_resource_config_editor.py` (`4/4` PASS). |
| 5 | **Security Findings & Filters (`/findings`)** | **PASS** | `ENGINE` source filter & `CG-ENG-STO-001-001` search verified; `FindingDetailDialog` displays `Why It Matters`, `Historical Detection Evidence`, `Already Compliant`, resolved notice, and disabled `Propose Remediation` button. |
| 6 | **Scan History (`/scans`)** | **PASS** | Displays `12` scan runs (`CG-ASSESS-008` latest), `Inspect` modal displays `LOCAL_SIMULATION`, `Resources`, and `Rules Checked` cleanly (`SCAN_MODAL_OK: True`). |
| 7 | **Security Assessment Engine** | **PASS (execution verified via `unittest`)** | Read-only live checks verified `GET /api/assessment/rules` (`200`, `15` rules) and `GET /api/assessment/summary` (`200`, `CG-ASSESS-008`), plus UI trigger controls. Live `POST /api/scans/assessment` execution was skipped on `cloudguard.db` to preserve DB state and verified instead in `test_assessment_engine.py` (`3/3` PASS) & `test_assessment_rules.py` (`16/16` PASS). |
| 8 | **Remediation Centre (`/remediation`)** | **PASS (mutations verified via `unittest`)** | Displays all `7` remediation records; `REM-007` displays `Finding Resolved` notice with approval/apply guarded; simulation disclaimer visible. Propose/approve/reject/simulated-apply state transitions verified in `test_remediation_guidance.py` (`4/4` PASS). |
| 9 | **Reports, PDF & CSV Exports (`/reports`)** | **PASS** | Executive summary compiles live SQLite metrics (`66.7%` posture, `14` resources, `28` findings, `7` remediations); CSV export generated valid `text/csv;charset=utf-8;` blob (`789` bytes); Print-to-PDF generated clean **3-page** executive report (`463,250` bytes, `p9_reports_export.pdf`) with zero blank trailing pages or clipped rows. |
| 10 | **Audit Logs & Auth Events (`/audit-logs`)** | **PASS** | Action filter `AUTH_LOGIN_FAILED` displays preserved historical row `#24` attributed to **`Unauthenticated Client`** (not `"Aarav Nair"`); `View Details` modal renders `Sanitized Event Metadata (LOCAL_SIMULATION)` with `attempted_principal` and zero `password_hash`/tokens. |
| 11 | **Settings & Theme Switching (`/settings`)** | **PASS (write persistence via `unittest`)** | Light/Dark theme switching works immediately across `SettingsPage` (`p9_03_settings_dark.png`), charts, and header; `Display Simulation Context Badges` & `Compact Table Density` controls present. |
| 12 | **Compliance (`/compliance`)** | **PASS** | Displays CIS AWS Foundations (`27.3%`), AWS FSBP (`25.0%`), and NIST CSF (`22.2%`) for `CG-ASSESS-008`, clearly labeled `Partial Coverage · LOCAL_SIMULATION` with `12` SEEDED findings excluded. |
| 13 | **Security Monitoring, Alerts & Timelines (`/monitoring`)** | **PASS** | Renders `4` Recharts SVGs, `System Telemetry` (`15` rules, SQLite connected, rev `b7bc5b8572f2`), `Active Security Alerts (8)` (`p9_04_monitoring.png`), `Unified Security Event Timeline`, and live `TopHeader` notification bell popover (`Security Alerts (LOCAL_SIMULATION)`). |

---

## 2. API, Build & Database Verification Results

### 2.1 Live Backend API Checks (`http://127.0.0.1:8000/api`)
- **Health (`GET /api/health`)**: `200 OK`, `environment_mode: LOCAL_SIMULATION`, `cloud_connection: NOT_CONFIGURED`, `database_connected: true`.
- **CORS Preflight (`OPTIONS /api/dashboard/summary`)**:
  - Allowed origin `http://127.0.0.1:5180` → `200 OK` with `Access-Control-Allow-Origin: http://127.0.0.1:5180`.
  - Unapproved origin `https://evil.example.com` → `400 Bad Request`, no `Access-Control-Allow-Origin`.
- **Authenticated GET Coverage (`200 OK` with `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, zero secret leaks)**:
  - Verified `/auth/me`, `/dashboard/summary`, `/dashboard/analytics`, `/resources`, `/findings`, `/scans`, `/assessment/rules`, `/assessment/summary`, `/remediations`, `/reports/overview`, `/audit-logs`, `/settings`, `/compliance/overview`, `/monitoring/overview`, `/monitoring/alerts`, `/monitoring/events`.
- **Auth Lifecycle & Revocation**:
  - `POST /api/auth/demo-login` → `200 OK` (`Cache-Control: no-store`).
  - `POST /api/auth/logout` → `200 OK`.
  - Replaying revoked token on `GET /api/dashboard/summary` → `401 Unauthorized` (`Authentication token has been revoked.`).
- **Unauthenticated `401` / Rate-Limit / `413` Checks**: Executed against isolated in-memory DBs in `unittest` (`56/56` PASS) rather than `cloudguard.db` to avoid mutating live SQLite logs.

### 2.2 Automated Test Suites & Frontend Build
- **Backend Regression Suite (`cd backend; .\.venv\Scripts\python.exe -m unittest discover -s tests -v`)**: **56/56 passed** in `49.292s` (`OK`) across `test_assessment_engine.py`, `test_assessment_rules.py`, `test_auth_audit.py`, `test_auth_hardening.py`, `test_compliance.py`, `test_observability.py`, `test_remediation_guidance.py`, `test_resource_config_editor.py`, and `test_risk_scoring.py`.
- **Frontend TypeScript Check (`npm run typecheck`)**: **PASS** (exit code `0`).
- **Frontend Production Build (`npm run build`)**: **PASS** (`2480` modules transformed cleanly in `58.27s`).

### 2.3 SQLite Database Integrity (`backend/cloudguard.db`, Read-Only)
- `PRAGMA integrity_check`: `ok`
- `PRAGMA foreign_key_check`: `[]` (0 violations)
- Row counts preserved intact: `users: 1`, `cloud_accounts: 1`, `cloud_resources: 14`, `scan_runs: 12`, `security_findings: 28`, `scan_finding_events: 124`, `scan_rule_results: 55`, `remediation_actions: 7`, `application_settings: 10`, `audit_logs: 47` (original `35` plus read-only session login/logout audit rows from live browser/API verification).

### 2.4 Responsive Layout (`390x844` Mobile)
- Checked `/dashboard`, `/audit-logs`, `/monitoring`, and `/reports` (`p9_05_mobile_reports.png`): all reported `innerWidth: 390` and `scrollWidth: 390` (zero horizontal overflow).

---

## 3. Frontend & Backend Errors Observed
- **JavaScript Console Errors:** `0`
- **Uncaught Page Exceptions:** `0`
- **Unexpected HTTP 4xx/5xx API Errors:** `0`

---

## 4. Security Observations
1. All protected API routes enforce `Depends(get_current_user)` and return `401` when unauthenticated or using expired/tampered/revoked JWTs.
2. Security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and `Cache-Control: no-store` on `/api/auth/*`) are active across live responses.
3. Metadata sanitization and anonymous actor attribution (`Unauthenticated Client` on `AUTH_LOGIN_FAILED` row `#24`) work consistently across `/audit-logs`, `/monitoring`, and `/dashboard`.
4. `LOCAL_SIMULATION` notices and `NOT_CONFIGURED` cloud connection status are visible across Welcome, Dashboard, Compliance, Reports, Settings, and Monitoring; zero false claims of live AWS/Azure/GCP connections were found.

---

## 5. Evidence Files (Captured in Conversation Scratch Directory)
- `p9_01_welcome.png` (1.5s pre-mount transition) & `p9_01b_welcome_settled.png` (settled WebGL `600x470` 3D hero)
- `p9_02_dashboard.png` (Desktop Light dashboard)
- `p9_03_settings_dark.png` (Desktop Dark Settings & Appearance)
- `p9_04_monitoring.png` (Security Monitoring & Telemetry)
- `p9_05_mobile_reports.png` (`390x844` Mobile Reports view)
- `p9_reports_export.pdf` (3-page Print-to-PDF export)

---

## 6. Issues Requiring Fixes (Ranked by Severity)

- **Critical / High:** **None discovered.**
- **Medium (Acceptable Architectural Trade-Offs for Local Simulation):**
  1. *Single-process in-memory JWT revocation & rate limiting (`security.py`, `rate_limit.py`):* Resets if the FastAPI process restarts; multi-worker deployment would require Redis or a SQLite table.
  2. *Browser JWT storage (`frontend/src/services/api.ts`):* Storing JWTs in `localStorage`/`sessionStorage` requires strict XSS hygiene (acceptable for local student demo; production would prefer `HttpOnly` cookies).
- **Low (Optional Polish / Observations):**
  1. *Cold-load transition on `WelcomePage` (`CloudGuardScene3D.tsx`):* Lazy-loading the `898 kB` Three.js bundle took ~5.3s in headless SwiftShader, with a brief blank hero right-column transition around `t=1.5s` (`p9_01_welcome.png`) before rendering cleanly (`p9_01b_welcome_settled.png`).
  2. *Large frontend production bundle chunk warnings (`vite build`):* `index` (`1,122.47 kB`) and `CloudGuardScene3D` (`898.12 kB`) exceed Vite's `500 kB` chunk warning threshold; splitting vendor chunks (`recharts`, `three`) via `manualChunks` could improve initial load performance.
  3. *Sidebar phase label:* Footer badge in `Sidebar.tsx` still displays `Phase 1` (`"Local Simulation · Phase 1"`) alongside `LOCAL_SIMULATION` notices (cosmetic only).
  4. *API docs openness (`main.py`):* `/api/docs` and `/api/openapi.json` remain publicly accessible (intentionally preserved per G7 exclusion).

---

## 7. Tests Not Executed Directly Against Live DB (Preservation Scope)
- Destructive or DB-mutating UI actions (`POST /api/scans/assessment`, `POST /api/resources/{id}/configuration` Save, `POST /api/remediations/*`, `POST /api/settings/preferences` Save, and repeated failed logins triggering `429`) were **not** executed against the live `cloudguard.db` to preserve seeded/historical records, and were verified instead through the isolated in-memory `unittest` suite (`56/56` PASS).

---

## 8. Final Readiness Assessment

**READY FOR DEMONSTRATION / SUBMISSION (LOCAL_SIMULATION).**  
All 13 modules, P1 CORS, P2–P8.3.3 JWT authentication & hardening, SQLite database integrity, Light/Dark themes, responsive layouts, CSV/PDF exports, and `56/56` backend tests passed with zero functional defects or blocking security issues.
