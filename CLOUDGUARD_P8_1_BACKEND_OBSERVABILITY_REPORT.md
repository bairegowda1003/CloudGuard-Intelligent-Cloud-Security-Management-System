# CLOUDGUARD – P8.1 BACKEND OBSERVABILITY FOUNDATION REPORT

## 1. Overview
Implemented **P8.1 – Backend Observability Foundation** for CloudGuard (`LOCAL_SIMULATION` only; zero frontend modifications; zero new dependencies or database migrations; zero real AWS integrations; P1–P7 functionality preserved).

---

## 2. Files Created & Modified

### Created
- `backend/app/services/observability_service.py` — Central read-only observability aggregator providing:
  - `get_monitoring_overview(db)`
  - `list_security_events(db, ...)`
  - `list_active_alerts(db, ...)`
  - `get_resource_timeline(db, resource_id, ...)`
  - `_sanitize_metadata(...)` & UTC datetime normalization `_as_utc(...)`
- `backend/app/schemas/monitoring.py` — Pydantic response schemas (`MonitoringOverviewOut`, `MonitoringEventsResponseOut`, `MonitoringAlertsResponseOut`, `ResourceTimelineResponseOut`, etc.).
- `backend/app/api/routes/monitoring.py` — JWT-protected API router under `/api/monitoring`.
- `backend/tests/test_observability.py` — Unit and ASGI API tests covering authentication, event aggregation/classification, `RE_DETECTED` filtering, secret redaction, alert generation, P5/P6 trend consistency, resource timeline ordering/404s, and empty database safety.

### Modified
- `backend/app/api/router.py` — Mounted `monitoring.router`.
- `backend/app/api/routes/resources.py` — Added `GET /api/resources/{resource_id}/timeline` protected by `Depends(get_current_user)`.

*(No frontend files were modified in P8.1.)*

---

## 3. APIs Implemented

All new monitoring endpoints enforce JWT Bearer authentication via `Depends(get_current_user)`:

1. **`GET /api/monitoring/overview`**
   - Returns unified `security_posture` (`0–100%` via P5 `get_posture_metrics`), `risk_index` (`0–100` via P5 `calculate_scan_risk_index`), open severity/priority counts, `pending_remediations_count`, P6 `compliance_percentage` & control coverage (`get_compliance_overview`), `latest_scan`, `alert_summary`, `historical_trends` across all `ScanRun` snapshots, and authenticated `system_telemetry` (SQLite connectivity, Alembic revision, rule catalogue count, table counts).
2. **`GET /api/monitoring/events`** (`?search=&severity=&category=&source=&include_redetected=false&page=1&page_size=25`)
   - Combines `AuditLog`, `ScanFindingEvent`, and `ScanRun` sorted newest-first without duplicating DB rows.
   - Excludes noisy repeated `RE_DETECTED` rows by default (`include_redetected=false`), optionally returning them when requested.
3. **`GET /api/monitoring/alerts`** (`?severity=&category=`)
   - Computes live actionable alerts from open `ENGINE` P1/Critical findings, `FAILED` assessment runs, `PENDING` remediation proposals (distinguishing obsolete proposals linked to `RESOLVED` findings), and simulated configuration updates.
4. **`GET /api/resources/{resource_id}/timeline`** (`?include_redetected=false`)
   - Returns chronological (newest-first) resource events combining inventory indexing, `CLOUD_RESOURCE` audit config updates, finding `DETECTED_NEW`/`RESOLVED` lifecycle transitions, remediation proposal/approval/apply records, and per-scan `ScanRuleResult` summaries; returns `404` when `resource_id` does not exist.

---

## 4. Database Queries & Event Sources Used
- **Zero schema changes / zero migrations / zero duplicate rows written.**
- Event and telemetry sources queried strictly read-only:
  - `audit_logs` (`AuditLog`, eager-loaded `user`)
  - `scan_finding_events` (`ScanFindingEvent`, eager-loaded `finding` -> `resource`, `scan_run`)
  - `scan_rule_results` (`ScanRuleResult`, eager-loaded `scan_run`)
  - `scan_runs` (`ScanRun`)
  - `remediation_actions` (`RemediationAction`, eager-loaded `finding` -> `resource`, `approver`)
  - `security_findings` (`SecurityFinding`, strictly keeping `ENGINE` separate from `SEEDED` alerts/posture)
  - `cloud_resources` & `cloud_accounts` (`CloudResource`, `CloudAccount`)
  - Read-only `alembic_version` check (gracefully handles isolated in-memory test schemas)

---

## 5. Authentication & Security Checks
- Verified **HTTP 401 Unauthorized** for unauthenticated requests to:
  - `GET /api/monitoring/overview`
  - `GET /api/monitoring/events`
  - `GET /api/monitoring/alerts`
  - `GET /api/resources/{resource_id}/timeline`
- Preserved public `GET /api/health` restricted strictly to minimal non-sensitive liveness status (no internal counts, alerts, emails, or config leaked).
- Implemented `_sanitize_metadata(...)` in `observability_service.py` to strip sensitive keys (`password`, `secret`, `token`, `hash`, `authorization`, `cookie`, `api_key`, `private_key`) before exposing event details.
- Explicitly labeled every monitoring response as `LOCAL_SIMULATION`.
- Preserved P1 CORS policy (`http://127.0.0.1:5180`, `http://localhost:5180`).

---

## 6. Automated Test & Live Verification Results

1. **Backend Unit & Integration Suite** (`python -m unittest discover -s tests -v`):
   - **40 / 40 tests passed** in `11.457s`:
     - All **36** existing P1–P7 tests (`test_assessment_engine`, `test_assessment_rules`, `test_compliance`, `test_remediation_guidance`, `test_resource_config_editor`, `test_risk_scoring`) passed with zero regressions.
     - All **4** new P8.1 observability tests in `test_observability.py` passed (`test_monitoring_endpoints_require_auth_and_health_stays_minimal`, `test_events_aggregation_redetected_filter_and_secret_redaction`, `test_alerts_generation_trends_and_p5_p6_consistency`, `test_empty_database_handled_cleanly`).
2. **Live HTTP API Verification (`http://127.0.0.1:8000`)**:
   - Verified CORS `OPTIONS` (`200`), unauthenticated `401` across all 4 new endpoints, minimal public `/api/health`, and live authenticated outputs:
     - `/api/monitoring/overview`: Posture `66.7%` (matching `/api/dashboard/summary`), Risk Index `52.1`, Compliance `25.0%` (matching `/api/compliance/overview`), `12` historical trend points.
     - `/api/monitoring/events`: `55` unified events by default (`RE_DETECTED` excluded), `159` events with `include_redetected=true`.
     - `/api/monitoring/alerts`: `7` live alerts (`3` Critical, `1` High, `1` Warning, `2` Info).
     - `/api/resources/1/timeline`: `17` chronological events for `cg-sim-customer-exports-s3`; `404` on `/api/resources/999999/timeline`.
   - Verified P1–P7 endpoints (`/api/dashboard/analytics`, `/api/findings`, `/api/remediations`, `/api/reports/overview`, `/api/audit-logs`) all returned `200 OK`.

---

## 7. Known Limitations
- **Backend Only (P8.1):** Frontend pages (`MonitoringPage.tsx`, live `TopHeader` notification bell, `AuditLogsPage` `CLOUD_RESOURCE`/metadata enhancements, and `ResourceDetailDialog` timeline UI) are intentionally out of scope until **P8.2**.
- **Event Aggregation Pagination:** `list_security_events` merges sorted slices from `AuditLog`, `ScanFindingEvent`, and `ScanRun` in memory before pagination, which is fast for local SQLite volumes but would benefit from a SQL `UNION ALL` view if scaled to tens of thousands of rows.
- **No Persistent Alert Acknowledgments:** Active alerts are dynamically derived from open findings, failed scans, pending remediations, and config logs rather than stored in a separate triaged-alerts table.
