# CLOUDGUARD – P6 COMPLIANCE ASSESSMENT REPORT

## 1. Overview
Implemented **P6 – Compliance Assessment** in CloudGuard (`LOCAL_SIMULATION` mode only; zero live AWS integrations; all Phase 1–5 records, routes, themes, and functionality preserved). CloudGuard now persists per-rule assessment outcomes (`PASS`, `FAIL`, `NOT_ASSESSED`) across scans and maps the 15 security rules to partial simulated subsets of **CIS AWS Foundations Benchmark**, **AWS Foundational Security Best Practices (FSBP)**, and **NIST Cybersecurity Framework (CSF)**.

---

## 2. Files Created & Modified

### Created
- `backend/app/models/scan_rule_result.py` — `ScanRuleResult` SQLAlchemy model persisting per-check (`scan_run_id`, `resource_id`, `rule_id`, `status`) outcomes (`PASS`, `FAIL`, `NOT_ASSESSED`).
- `backend/migrations/versions/b7bc5b8572f2_p6_compliance_assessment.py` — Alembic migration creating `scan_rule_results` without deleting or modifying existing rows.
- `backend/app/services/compliance_service.py` — Central compliance mapping, percentage calculator, and scan history resolver (`CIS_AWS`, `AWS_FSBP`, `NIST_CSF`).
- `backend/app/schemas/compliance.py` — Pydantic response schemas (`ComplianceOverviewOut`, `ComplianceFrameworkDetailOut`, `ComplianceControlOut`, etc.).
- `backend/app/api/routes/compliance.py` — JWT-authenticated compliance API router (`/api/compliance/*`).
- `backend/tests/test_compliance.py` — Unit and API tests for P6 compliance endpoints, persistence, `NOT_ASSESSED` handling, and `SEEDED` exclusion.
- `frontend/src/pages/CompliancePage.tsx` — Compliance Assessment dashboard, framework cards, historical scan selector, control table, filters, and resource check inspection modal.

### Modified
- `backend/app/models/__init__.py`, `backend/app/models/scan_run.py`, `backend/app/models/cloud_resource.py` — Registered `ScanRuleResult` and ORM relationships.
- `backend/app/services/assessment_service.py` — Persisted every evaluated `(resource, rule)` outcome (`PASS`, `FAIL`, `NOT_ASSESSED`) into `scan_rule_results` inside `run_simulated_assessment`.
- `backend/app/api/router.py` — Mounted `compliance.router`.
- `backend/app/schemas/report.py`, `backend/app/api/routes/reports.py` — Integrated `compliance_summary` into `GET /api/reports/overview`.
- `frontend/src/App.tsx`, `frontend/src/components/layout/Sidebar.tsx`, `frontend/src/components/layout/TopHeader.tsx` — Added `/compliance` route, sidebar navigation link, and header breadcrumb.
- `frontend/src/components/ui/badge.tsx` — Styled `COMPLIANT`/`PASS` (`secure`) and `NON_COMPLIANT`/`FAIL` (`critical`) status badges.
- `frontend/src/types/api.ts`, `frontend/src/services/api.ts` — Added TypeScript types and client methods (`getComplianceOverview`, `getComplianceFrameworkDetail`).
- `frontend/src/pages/ReportsPage.tsx` — Added the **Compliance Assessment Report** template, preview modal, CSV export, and printable PDF section.

---

## 3. Database Changes & Data Preservation
- **Migration Applied:** `9dbb137a2d6e -> b7bc5b8572f2 (p6_compliance_assessment)`.
- **New Table:** `scan_rule_results` with foreign keys to `scan_runs.id` and `cloud_resources.id`, `CheckConstraint("status IN ('PASS', 'FAIL', 'NOT_ASSESSED')")`, unique constraint `uq_scan_rule_results_scan_res_rule`, and indexed lookup columns.
- **Record Preservation Verified:** Before running the first P6 assessment scan, all pre-existing SQLite counts remained intact (`14` resources, `28` findings, `11` scans, `5` remediations, `20` audit logs). Subsequent scan `CG-ASSESS-008` preserved historical scan rows and persisted `55` per-rule evaluation rows.

---

## 4. Compliance Mapping & Scoring Rules

All 15 CloudGuard assessment rules are mapped cleanly as **partial, simulated framework coverage**:

- **CIS AWS Foundations Benchmark (`CIS_AWS` — 12 selected controls):**
  - `CIS-1.10` (`IAM-002`), `CIS-1.14` (`IAM-004`), `CIS-1.16` (`IAM-001`, `IAM-003`), `CIS-2.1.1` (`STO-002`), `CIS-2.1.3` (`STO-003`), `CIS-2.1.5` (`STO-001`), `CIS-2.2.1` (`CMP-002`), `CIS-3.1` (`LOG-001`), `CIS-3.6` (`STO-004`), `CIS-5.1` (`NET-003`), `CIS-5.2` (`NET-001`), `CIS-5.3` (`NET-002`).
- **AWS Foundational Security Best Practices (`AWS_FSBP` — 13 selected controls):**
  - `FSBP-IAM.1` (`IAM-001`), `FSBP-IAM.3` (`IAM-004`), `FSBP-IAM.5` (`IAM-002`), `FSBP-IAM.21` (`IAM-003`), `FSBP-S3.2` (`STO-001`), `FSBP-S3.4` (`STO-002`), `FSBP-S3.9` (`STO-004`), `FSBP-S3.14` (`STO-003`), `FSBP-EC2.7` (`CMP-002`), `FSBP-EC2.8` (`CMP-001`), `FSBP-EC2.10` (`CMP-003`), `FSBP-EC2.19` (`NET-001`, `NET-002`, `NET-003`), `FSBP-CT.1` (`LOG-001`).
- **NIST Cybersecurity Framework (`NIST_CSF` — 10 selected controls):**
  - `NIST-PR.AC-1` (`IAM-004`), `NIST-PR.AC-4` (`IAM-001`, `IAM-003`), `NIST-PR.AC-5` (`NET-001`, `NET-002`, `NET-003`), `NIST-PR.AC-7` (`IAM-002`), `NIST-PR.DS-1` (`STO-002`, `CMP-002`), `NIST-PR.DS-5` (`STO-001`), `NIST-PR.IP-1` (`CMP-001`, `STO-003`), `NIST-PR.PT-1` (`LOG-001`), `NIST-DE.AE-3` (`STO-004`), `NIST-DE.CM-1` (`CMP-003`).

### Scoring Guarantees
- `COMPLIANT`: All mapped checks passed (`failed == 0`, `passed > 0`, `not_assessed == 0`).
- `NON_COMPLIANT`: One or more mapped checks failed (`failed > 0`).
- `NOT_ASSESSED`: Zero assessed checks (e.g., `LOG-001` where `audit_logging_enabled` is absent) or unassessed checks present with no failures.
- **Compliance Percentage Formula:** `compliant_controls / (compliant_controls + non_compliant_controls) * 100`. **`NOT_ASSESSED` is never counted as `PASS`.**
- **`SEEDED` Exclusion:** All `12` Phase 1 `SEEDED` findings are strictly excluded from compliance scoring and control rollups.

---

## 5. Authenticated API Endpoints

- `GET /api/compliance/overview` (supports optional `?scan_id=<int>`) — Returns overall compliance summary, framework cards, `SEEDED` exclusion count, and historical `ASSESSMENT_ENGINE` scan selector options.
- `GET /api/compliance/frameworks/{framework_code}` (supports `?scan_id=`, `?status=`, `?resource_type=`, `?search=`) — Returns control-level rollups and resource-level check breakdowns.
- `GET /api/reports/overview` — Extended with `compliance_summary` containing framework summaries and all mapped control rows.

All endpoints enforce JWT authentication via `Depends(get_current_user)` (returning `401` when unauthenticated) and preserve P1 CORS (`http://127.0.0.1:5180`, `http://localhost:5180`).

---

## 6. Frontend & Reports Implementation

- **Compliance Page (`/compliance`)**:
  - Historical assessment scan dropdown (`Persisted` vs `Legacy` labels) and `Run Assessment` action button.
  - 5 top metric cards + 3 interactive framework summary cards displaying compliance `%`, progress bar, `Compliant`, `Non-Compliant`, and `Not Assessed` counts, and explicit partial/simulated notices.
  - Filterable control table (`Search`, `Framework`, `Status`, `Resource Type`) and control inspection dialog listing mapped rules and resource-level `PASS`/`FAIL`/`NOT_ASSESSED` check details with Light/Dark theme support.
- **Reports Page (`/reports`)**:
  - Added **Compliance Assessment Report** template card, in-app preview modal, CSV export (`cloudguard-compliance-assessment-<date>.csv`), and printable PDF compliance summary section.

---

## 7. Verification & Test Results

1. **Backend Unit & Integration Tests** (`python -m unittest discover -s tests -v`):
   - **32 / 32 tests passed** (`3.244s`), including 4 new P6 tests verifying unauthenticated `401`, `PASS`/`FAIL`/`NOT_ASSESSED` persistence, multi-scan history preservation, S3 remediation compliance improvement, `SEEDED` exclusion, and `GET /api/reports/overview` integration.
2. **Frontend Typecheck & Production Build**:
   - `npm run typecheck` (`tsc --noEmit`): exited `0`.
   - `npm run build` (`tsc -b && vite build`): exited `0` (`2479` modules built cleanly).
3. **Live HTTP API & Headless Chrome Regression (`127.0.0.1:8000` & `127.0.0.1:5180`)**:
   - CORS `OPTIONS` (`200`), unauthenticated `401` across protected compliance/report/dashboard endpoints, authenticated login, and live P6 scan `CG-ASSESS-008` (`55` rule checks persisted):
     - `CIS_AWS`: `27.3%` (`3` Compliant, `8` Non-Compliant, `1` Not Assessed `CIS-3.1`)
     - `AWS_FSBP`: `25.0%` (`3` Compliant, `9` Non-Compliant, `1` Not Assessed `FSBP-CT.1`)
     - `NIST_CSF`: `22.2%` (`2` Compliant, `7` Non-Compliant, `1` Not Assessed `NIST-PR.PT-1`)
     - Overall Compliance: `25.0%`; `SEEDED` excluded: `12`.
   - Headless Chrome verified `/compliance` rendering, `NOT_ASSESSED` filter (`CIS-3.1`), control inspection modal, Light/Dark theme toggle, `/reports` Compliance Assessment card, PDF generation (`457,630` bytes, `2` pages via `/MediaBox`), `/dashboard`, `/findings`, and `/resources` with zero console exceptions.

---

## 8. Known Limitations
- **Partial & Simulated Scope:** Compliance frameworks cover selected subsets of controls mapped strictly to the 15 CloudGuard local simulation rules, not complete official AWS/CIS/NIST control catalogs or live cloud telemetry.
- **Unassessed Logging Control (`LOG-001`):** Seeded simulated resource configurations do not populate `audit_logging_enabled`, so logging controls (`CIS-3.1`, `FSBP-CT.1`, `NIST-PR.PT-1`) intentionally remain `NOT_ASSESSED`.
- **Legacy Pre-P6 Scans:** Older scans (`CG-ASSESS-001`..`CG-ASSESS-007`) created before the `scan_rule_results` migration do not have stored check rows and display a read-only dry-run fallback when inspected unless a new scan is run.
