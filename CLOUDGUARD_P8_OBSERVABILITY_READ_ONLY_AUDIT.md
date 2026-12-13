# CLOUDGUARD P8 – SECURITY OBSERVABILITY & MONITORING
## Phase 1: Complete Read-Only Audit Report

**Audit Date:** 2026-12-13  
**Environment:** `LOCAL_SIMULATION` (No live AWS integration)  
**Scope:** Strictly read-only inspection of backend APIs, services, SQLite schema/records, and React frontend components (Phases P1–P7 verified preserved; zero source files or database records modified).

---

## Status Classification Key
- **Already implemented:** Functional end-to-end in code and verified in SQLite.
- **Partially implemented:** Core foundation or static placeholder exists, but lacks live data, filtering, correlation, or end-to-end linkage.
- **Not implemented:** Capability does not exist yet in backend or frontend.
- **Unable to verify:** Not observable from static/SQLite inspection alone without runtime mutation.

---

## 1. Executive Summary

CloudGuard (P1–P7) already captures substantial security telemetry in SQLite across four distinct tables (`audit_logs`: `23` rows, `scan_finding_events`: `124` rows, `scan_rule_results`: `55` rows, and `scan_runs`: `12` rows) alongside contextual risk scoring (P5), compliance snapshots (P6), and remediation workflow history (P7).

However, **security observability is fragmented** across disconnected pages and tables, and several user-facing monitoring surfaces remain static or incomplete:
1. The global bell notifications menu in `TopHeader.tsx` (`Simulation Notifications`) is **100% hardcoded** to 3 static Phase 1 alerts (`CG-SIM-001`, `"2 remediation preview actions"`, `"Phase 1 Local Mode Active"`).
2. There is **no unified security event & alert stream** classifying events (`CRITICAL`, `HIGH`, `WARNING`, `INFO`) or correlating finding detections, resolutions, config changes, and remediation proposals.
3. Resources lack a **Resource-Level Activity Timeline** showing configuration updates, rule state transitions, and remediation proposals in one chronological view.
4. `AuditLogsPage.tsx` omits **`CLOUD_RESOURCE`** from its Entity Type filter dropdown (even though P4 logs `SIMULATED_RESOURCE_CONFIGURATION_UPDATED` with `entity_type="CLOUD_RESOURCE"`), lacks action/status/date filters, and cannot inspect `metadata_json`.
5. Authentication endpoints (`/api/auth/demo-login`, `/api/auth/logout`) **do not emit audit log events** for successful or failed logins.
6. `/api/health` reports static Phase 1 metadata (`version: "1.0.0-phase1"`, `phase: "Phase 1..."`) and exposes no system telemetry metrics (DB tables, active alerts, scan freshness).

---

## 2. Existing Observability Functionality

| Capability | Status | Current Implementation |
|---|---|---|
| **Security Event Audit Trail** | **Already implemented** (basic) | `AuditLog` (`backend/app/models/audit_log.py`), `GET /api/audit-logs` (`audit_logs.py`), and `AuditLogsPage.tsx` provide paginated chronological audit logs with search and `entity_type` filter. |
| **Scan Execution & Diff Tracking** | **Already implemented** | `ScanRun` (`scan_run.py`) and `ScanFindingEvent` (`scan_finding_event.py`) track `DETECTED_NEW`, `RE_DETECTED`, and `RESOLVED` events per scan; exposed on `ScanHistoryPage.tsx`. |
| **Per-Rule Telemetry Checks (P6)** | **Already implemented** | `ScanRuleResult` (`scan_rule_result.py`) stores `PASS`, `FAIL`, and `NOT_ASSESSED` check records per `(scan_run_id, resource_id, rule_id)`. |
| **Dashboard Trends & Charts** | **Partially implemented** | `DashboardCharts.tsx` visualizes `risk_trend` (`Scan Risk Index`), `findings_by_severity`, and `resource_security_overview` using `GET /api/dashboard/analytics` (`dashboard_service.py`). |
| **Dashboard Activity Feed** | **Partially implemented** | `RecentFindingsAndActivity.tsx` (`recent_activity` in `dashboard_service.py`) merges top 4 `AuditLog` + 2 `ScanRun` + 2 `CloudResource` + 2 `SecurityFinding` rows (capped at 8, no dedicated filtering). |
| **TopHeader Alert Bell** | **Partially implemented (Stubbed)** | `TopHeader.tsx` (`lines 106–162`) renders a static bell icon with a red badge and 3 hardcoded JSX alert cards; zero API integration. |
| **Service Health Endpoint** | **Partially implemented** | `GET /api/health` (`health.py`) executes `SELECT 1` and returns static `settings.VERSION` and `"Phase 1 (Frontend + Database Foundation)"`. |
| **Resource-Level Activity Timeline** | **Not implemented** | `ResourceDetailDialog.tsx` (`GET /api/resources/{id}`) displays current configuration snapshot and findings only; no historical timeline per resource. |
| **Security Alert Triage / Rules Engine Telemetry** | **Not implemented** | No dedicated active alert feed for Critical/P1 exposures, newly introduced misconfigurations, or failing scans. |
| **Posture History Timeline** | **Not implemented** | `ScanRun.summary_json` stores `posture_score` per scan, but `risk_trend` only plots `Scan Risk Index` (`calculate_scan_risk_index`) and `total_findings`, not historical Security Posture `%` or Compliance `%` over time. |
| **Authentication Event Monitoring** | **Not implemented** | `auth.py` (`/demo-login`, `/logout`) writes zero `AuditLog` entries on login success, invalid credentials, or logout. |

---

## 3. Missing Functionality & Identified Gaps

1. **Unified Security Event & Alert Monitoring Hub**: No consolidated endpoint or UI view aggregating categorized security events across `audit_logs`, `scan_finding_events`, and high-priority `security_findings`.
2. **Real Live Notifications in `TopHeader.tsx`**: Clicking the bell shows outdated Phase 1 sample strings rather than live open P1/Critical findings, pending remediations, failed scans, or recent config changes.
3. **Resource Activity Timeline**: No API (`GET /api/resources/{id}/timeline`) or UI timeline showing when a resource's config changed (`SIMULATED_RESOURCE_CONFIGURATION_UPDATED`), which scans detected/resolved findings (`ScanFindingEvent`), or which remediations were proposed/applied.
4. **Incomplete Audit Filtering & Metadata Inspection**:
   - `AuditLogsPage.tsx` entity filter misses `CLOUD_RESOURCE`.
   - No `action` dropdown, `severity` classification filter, or `metadata_json` detail drawer on `AuditLogsPage.tsx` (even though `audit_logs.py` already parses `metadata` and accepts `action` query param).
5. **Security Posture & Compliance Over Time**: Historical scan `posture_score` (saved in `ScanRun.summary_json`) and historical `ScanRuleResult` compliance percentages are not charted as longitudinal posture trends.
6. **Auth Security Telemetry**: Brute-force/invalid demo login attempts (`401`) and sign-in/sign-out events (`auth.py`) are invisible in `audit_logs`.
7. **Inconsistent Labeling in `RecentActivityItem`**: `dashboard_service.py` hardcodes `actor="Simulation Seed"` on `ScanRun` items even for live `ASSESSMENT_ENGINE` scans (`CG-ASSESS-001`..`008`), and labels recent finding activity `actor="Seeded Assessment"`.

---

## 4. Backend Audit Findings

1. **`backend/app/api/routes/health.py` (`get_health`)**:
   - **Status:** Partially implemented.
   - Executes `SELECT 1` for SQLite connectivity, but `phase="Phase 1 (Frontend + Database Foundation)"` (`line 27`) and `version=settings.VERSION` (`"1.0.0-phase1"` in `config.py`) are stale. Does not report rule engine readiness (`15` rules), Alembic migration health, latest assessment timestamp, or active P1 alert counts (Note: keep detailed internal stats behind JWT auth routes, keeping public `/api/health` minimal!).
2. **`backend/app/api/routes/auth.py` (`demo_login`, `logout`)**:
   - **Status:** Not implemented for observability.
   - Failed logins (`401` on invalid credentials) and successful login/logout actions never record `AuditLog` events (`AUTH_LOGIN_SUCCESS`, `AUTH_LOGIN_FAILED`, `AUTH_LOGOUT`).
3. **`backend/app/api/routes/audit_logs.py` (`list_audit_logs`)**:
   - **Status:** Partially implemented.
   - Protected by `Depends(get_current_user)`, supports `search`, `action`, and `entity_type`, and returns parsed `metadata`. Lacks date range filtering (`from_date`/`to_date`), `status` filter (e.g., `FAILED`/`SUCCESS`), summary facet counts (available actions & entity types), and event severity classification.
4. **`backend/app/services/dashboard_service.py` (`get_dashboard_analytics`)**:
   - **Status:** Partially implemented.
   - `risk_trend` computes `calculate_scan_risk_index` across `ScanRun` rows, while `recent_activity` queries small fixed limits (`AuditLog` 4, `ScanRun` 2, `CloudResource` 2, `SecurityFinding` 2) and mislabels engine runs as `"Simulation Seed"`. Does not read `summary_json["posture_score"]` or compute compliance trend series.
5. **`backend/app/services/assessment_service.py` & `compliance_service.py` & `remediation_guidance_service.py`**:
   - **Status:** Already implemented event producers.
   - Emit `ASSESSMENT_SCAN_COMPLETED`, `ASSESSMENT_SCAN_FAILED`, `ScanFindingEvent` (`DETECTED_NEW`, `RE_DETECTED`, `RESOLVED`), `ScanRuleResult` (`PASS`, `FAIL`, `NOT_ASSESSED`), and `REMEDIATION_*` audit events cleanly—ready to feed unified observability queries without duplicating engine logic.
6. **`backend/app/api/routes/resources.py` (`_serialize_resource_detail`, `update_simulated_resource_configuration`)**:
   - **Status:** Partially implemented.
   - Emits `SIMULATED_RESOURCE_CONFIGURATION_UPDATED` with before/after config JSON in `AuditLog.metadata_json`, but `GET /api/resources/{id}` does not expose a chronological resource timeline.

---

## 5. Frontend Audit Findings

1. **`frontend/src/components/layout/TopHeader.tsx` (`lines 106–162`)**:
   - **Status:** Partially implemented (hardcoded stub).
   - Notification bell displays hardcoded `3 Sample Alerts` referencing Phase 1 strings regardless of live SQLite state, alerts count, or remediations.
2. **`frontend/src/pages/AuditLogsPage.tsx` (`lines 92–179`)**:
   - **Status:** Partially implemented.
   - Missing `CLOUD_RESOURCE` in `entityType` `<Select>`, missing `action` filter UI (even though `api.getAuditLogs({ action })` exists in `services/api.ts`), and table rows do not expand/open a detail dialog to inspect structured `metadata` (such as before/after configuration snapshots or failed scan errors).
3. **`frontend/src/components/dashboard/DashboardCharts.tsx`**:
   - **Status:** Already implemented (light/dark theme aware).
   - Uses dynamic `MutationObserver` over `.dark` class (`lines 22–59`) cleanly adapting grid/ticks/tooltips. Can be extended or reused cleanly for historical posture/compliance trend visualization without breaking theme polarity.
4. **`frontend/src/components/resources/ResourceDetailDialog.tsx`**:
   - **Status:** Partially implemented.
   - Shows current configuration, risk score/rationale, and findings, but has no Activity Timeline tab/section tracing config updates and rule transitions.
5. **`frontend/src/pages/ScanHistoryPage.tsx`**:
   - **Status:** Already implemented (`ASSESSMENT_ENGINE` vs `SEEDED`, scan detail diff modal, `15`-rule catalogue tab). Compatible with Light and Dark themes.
6. **Dedicated Monitoring / Security Alerts Page**:
   - **Status:** Not implemented (no route in `App.tsx`, no entry in `Sidebar.tsx`, no `PAGE_META` entry in `TopHeader.tsx`).

---

## 6. Database & Event-Storage Findings

Direct read-only inspection of `backend/cloudguard.db` confirms:
- **`audit_logs` (`23` rows total)**:
  - Actions observed: `ASSESSMENT_SCAN_COMPLETED` (`8`), `AWS_CONNECTION_CHECK` (`1`), `DEMO_SESSION_INITIALIZED` (`1`), `FINDING_TRIAGED` (`1`), `REMEDIATION_APPROVED_PREVIEW` (`1`), `REMEDIATION_APPROVED_SIMULATED` (`2`), `REMEDIATION_PROPOSED_SIMULATED` (`2`), `REMEDIATION_REJECTED_PREVIEW` (`1`), `REMEDIATION_SIMULATION_APPLIED` (`1`), `SCAN_RECORD_ARCHIVED` (`1`), `SETTINGS_PREFERENCES_UPDATED` (`2`), `SIMULATED_RESOURCE_CONFIGURATION_UPDATED` (`1`), `SIMULATION_INVENTORY_LOADED` (`1`).
  - Entity types observed: `SCAN_RUN` (`9`), `REMEDIATION_ACTION` (`7`), `SYSTEM` (`3`), `CLOUD_ACCOUNT` (`1`), `CLOUD_INTEGRATION` (`1`), `CLOUD_RESOURCE` (`1`), `SECURITY_FINDING` (`1`).
- **`scan_finding_events` (`124` rows total)**: `DETECTED_NEW` (`16`), `RESOLVED` (`4`), `RE_DETECTED` (`104`).
- **`scan_rule_results` (`55` rows total, from `CG-ASSESS-008`)**: `PASS` (`28`), `FAIL` (`12`), `NOT_ASSESSED` (`15`).
- **`scan_runs` (`12` rows total)**: `ASSESSMENT_ENGINE` (`8` `COMPLETED`), `SEEDED` (`4` `COMPLETED`).
- **Schema & Storage Observations**:
  - **Strength:** Every historical table already carries indexed UTC timestamps (`created_at`, `assessed_at`, `started_at`, `detected_at`), foreign keys, and JSON metadata columns.
  - **Gaps:**
    1. `audit_logs` has no dedicated `severity` or `event_category` column (currently only `status` extracted from `metadata_json`).
    2. There is no `alert_states` / `security_alerts` persistence (or acknowledgment/dismissal state) if alerts are persisted—though live dynamic alerts derived from P5 Critical/P1 findings + failed scans + overdue approvals + config changes work cleanly without mandatory new tables (or with an optional lightweight alert-acknowledgment model if persistent triage is desired).
    3. `audit_logs.metadata_json` for failed scans or auth failures must remain careful never to persist passwords, tokens, or sensitive headers.

---

## 7. Security & Authentication Considerations

1. **JWT Enforcement on All New Observability Endpoints**:
   - Every `/api/observability/*` or `/api/monitoring/*` and `/api/resources/{id}/timeline` endpoint MUST use `dependencies=[Depends(get_current_user)]` (`401` on unauthenticated calls).
   - Keep public `GET /api/health` restricted strictly to non-sensitive liveness status (`healthy`/`degraded`, `database_connected`, `LOCAL_SIMULATION`, `NOT_CONFIGURED`)—never leak user emails, finding counts, DB file paths, or audit logs on unauthenticated `/api/health`. Detailed system monitoring metrics belong under authenticated monitoring endpoints.
2. **Sensitive Data Hygiene in Auth & Audit Logs**:
   - When adding login/logout audit logging (`AUTH_LOGIN_SUCCESS`, `AUTH_LOGIN_FAILED`), record only sanitized email/user reference and generic reason—NEVER log plaintext passwords, password hashes, JWT strings, or `Authorization` headers.
3. **Simulated Monitoring Integrity**:
   - All observability indicators, alert counts, and resource timelines must display explicit `LOCAL_SIMULATION` / `Simulated Telemetry` context—never claim real-time AWS CloudTrail, GuardDuty, or CloudWatch streaming.
4. **Preserve P1 CORS & Existing API Contracts**:
   - Keep `http://127.0.0.1:5180` / `http://localhost:5180` CORS policy (`GET`, `POST`, `OPTIONS`) intact and avoid breaking `AuditLogsPage` pagination or `DashboardAnalyticsResponse`.

---

## 8. Recommended P8 Feature List (Non-Duplicative)

To complement P1–P7 without duplicating Scan History, Findings, Compliance, or Audit Logs:
1. **Central `observability_service.py`**:
   - **Active Security Alerts Feed**: Prioritized alerts computed from live SQLite state: P1/Critical `ENGINE` findings, `ASSESSMENT_SCAN_FAILED` runs, unassessed coverage gaps (`LOG-001`), pending remediations, and simulated configuration changes.
   - **Unified Categorized Security Event Stream**: Normalizes events from `audit_logs`, `scan_finding_events` (`DETECTED_NEW`, `RESOLVED`), and `scan_runs` with severity (`CRITICAL`, `HIGH`, `WARNING`, `INFO`) and category (`POSTURE`, `FINDING_LIFECYCLE`, `CONFIG_CHANGE`, `REMEDIATION`, `ASSESSMENT`, `AUTH`).
   - **Longitudinal Posture & Compliance Trend Series**: Computes Security Posture (`0–100%`), Scan Risk Index (`0–100`), open finding deltas, and P6 framework compliance trend across completed `ASSESSMENT_ENGINE` scans.
   - **Authenticated System Health & Telemetry Snapshot**: Database row/table counts, Alembic head status/schema readiness, rule engine count (`15`), latest scan latency/status, and `LOCAL_SIMULATION` connection boundary.
   - **Resource-Level Activity Timeline**: Chronological per-resource history joining `AuditLog` (`CLOUD_RESOURCE`), `ScanFindingEvent` (detections/resolutions), `ScanRuleResult`, and `RemediationAction` records.
2. **Live TopHeader Notifications Popover**: Replace hardcoded 3 sample alerts with live alerts from the authenticated monitoring alert endpoint, including badge count and deep-links to `/monitoring`, `/findings`, and `/remediation`.
3. **Security Monitoring Page (`/monitoring` under Security Operations)**:
   - Interactive alerts banner + triage filter, system health & telemetry KPI cards, Security Posture & Risk Trend chart, and filterable live Event Stream with metadata inspection.
4. **Targeted Existing UI Upgrades**:
   - **`AuditLogsPage.tsx`**: Add `CLOUD_RESOURCE` entity filter, `action` filter, and a Metadata Inspection modal for `log.metadata`.
   - **`ResourceDetailDialog.tsx`**: Add a compact **Resource Activity Timeline** section showing chronological events for that resource.
   - **`auth.py` & `health.py`**: Emit sanitized `AUTH_LOGIN_SUCCESS` / `AUTH_LOGIN_FAILED` / `AUTH_LOGOUT` audit logs cleanly, and align `/api/health` phase/version strings.

---

## 9. Implementation Priority

- **P1 (High Priority — Critical Gaps & Honest Telemetry):**
  1. Central `observability_service.py` + JWT-protected `/api/monitoring/overview`, `/api/monitoring/events`, `/api/monitoring/alerts`, `/api/resources/{id}/timeline`.
  2. Replace hardcoded Phase 1 alerts in `TopHeader.tsx` with live authenticated alerts feed.
  3. Fix missing `CLOUD_RESOURCE` option, add `action` filter + metadata modal in `AuditLogsPage.tsx`, and fix `dashboard_service.py` `actor` labeling for `ASSESSMENT_ENGINE` scans.
  4. Add sanitized `AUTH_LOGIN_SUCCESS` / `AUTH_LOGIN_FAILED` / `AUTH_LOGOUT` events in `auth.py`.
- **P2 (Medium Priority — Core Monitoring Workspace & Resource Timeline):**
  5. Create `MonitoringPage.tsx` (`/monitoring` route & sidebar entry) featuring System Health cards, Alert Queue, Longitudinal Posture/Risk Trend chart, and Unified Event Stream.
  6. Add **Resource Activity Timeline** inside `ResourceDetailDialog.tsx`.
- **P3 (Enhancement — Export & Alert Polish):**
  7. Add CSV/JSON event log export from Audit Logs / Monitoring, alert acknowledgment persistence (only if explicit triage persistence is required via minimal Alembic migration), and update stale `"Phase 1"` string in `health.py`/`config.py`.

---

## 10. Proposed Implementation Plan & Sequence

1. **Step 1 — Backend Core Service (`observability_service.py`)**: Aggregate live alerts, normalized events (with severity/category classification), longitudinal scan posture/compliance history, authenticated system telemetry summary, and resource timeline builders without duplicating P5/P6 formulas.
2. **Step 2 — Backend Auth Audit & Routes**: Update `auth.py` (login/logout audit events), `dashboard_service.py` (accurate scan actor label), `resources.py` (`GET /api/resources/{id}/timeline`), add `schemas/monitoring.py` + `routes/monitoring.py` (`Depends(get_current_user)`), and register in `router.py`.
3. **Step 3 — Frontend API & Global Header Alerts**: Update `types/api.ts`, `services/api.ts`, and replace static notifications in `TopHeader.tsx` with live fetched alerts + Light/Dark styling.
4. **Step 4 — Dedicated Monitoring Page & Existing Enhancements**: Build `MonitoringPage.tsx`, add `/monitoring` to `App.tsx`, `Sidebar.tsx`, and `TopHeader.tsx` `PAGE_META`; add `CLOUD_RESOURCE` + metadata modal to `AuditLogsPage.tsx`; add Resource Activity Timeline to `ResourceDetailDialog.tsx`.
5. **Step 5 — Comprehensive Testing & Regression**: Run backend tests (`unittest` for auth audit logs, `/api/monitoring/*`, `/api/resources/{id}/timeline`, 401 checks), `npm run typecheck`, `npm run build`, and headless Chrome checks across Light & Dark themes and P1–P7 regression.

---

## 11. Files Likely to Require Changes

- **New Backend Files:**
  - `backend/app/services/observability_service.py`
  - `backend/app/schemas/monitoring.py`
  - `backend/app/api/routes/monitoring.py`
  - `backend/tests/test_observability.py`
- **Modified Backend Files:**
  - `backend/app/api/router.py`, `backend/app/api/routes/auth.py`, `backend/app/api/routes/resources.py`, `backend/app/api/routes/health.py`
  - `backend/app/services/dashboard_service.py`
  - *(Optional only if alert acknowledgment persistence is added)* `backend/app/models/` + new Alembic migration.
- **New Frontend Files:**
  - `frontend/src/pages/MonitoringPage.tsx`
- **Modified Frontend Files:**
  - `frontend/src/App.tsx`, `frontend/src/components/layout/Sidebar.tsx`, `frontend/src/components/layout/TopHeader.tsx`
  - `frontend/src/types/api.ts`, `frontend/src/services/api.ts`
  - `frontend/src/pages/AuditLogsPage.tsx`, `frontend/src/components/resources/ResourceDetailDialog.tsx`

---

## 12. Risks, Dependencies & Testing Requirements

- **Technical Risks:**
  1. *High event volume duplication:* `ScanFindingEvent` currently contains `104` `RE_DETECTED` rows vs `16` `DETECTED_NEW` and `4` `RESOLVED`. Streaming raw `RE_DETECTED` rows by default would flood monitoring feeds; P8 must filter/prioritize state transitions (`DETECTED_NEW`, `RESOLVED`) while keeping `RE_DETECTED` optional.
  2. *Duplicate dashboard charts:* Adding redundant charts identical to Dashboard wastes space; Monitoring should emphasize operational posture progression over time, event volume by category/severity, and live alerts.
  3. *Performance on 8 GB RAM laptops:* Avoid auto-polling every second; use controlled manual refresh or gentle `30s–60s` polling paused when tab is hidden (`document.hidden`).
  4. *Secret leakage in auth audit logs:* Strictly never log submitted passwords or tokens during `AUTH_LOGIN_FAILED` / `AUTH_LOGIN_SUCCESS`.
- **Dependencies:** Zero new npm or pip packages required (reuses existing Recharts, Lucide React, Tailwind CSS variables, SQLAlchemy, and Pydantic).
- **Testing Requirements:**
  - Backend unit/API tests (`unittest`): `401` on all `/api/monitoring/*` and `/api/resources/{id}/timeline` endpoints when unauthenticated; valid alerts/events generation; `AUTH_LOGIN_SUCCESS`/`FAILED`/`LOGOUT` logging without secret leakage; resource timeline accuracy; all 36 existing P1–P7 tests passing.
  - Frontend: `npm run typecheck`, `npm run build`, and headless Chrome verification of `TopHeader` live alerts popover, `/monitoring` charts/filters, `AuditLogsPage` (`CLOUD_RESOURCE` + metadata modal), `ResourceDetailDialog` timeline, and Light/Dark theme consistency.

---

### Audit Verification & Clean State Confirmation
All findings were obtained strictly via read-only inspection (`read_file` and read-only SQLite `SELECT` queries); zero application source files, packages, or database records were modified. **Stopping here prior to P8 implementation.**
