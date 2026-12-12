# CloudGuard P4 – Simulated Cloud Security Assessment Engine Report

## 1. Existing Architecture Inspected

Before editing files, the existing Phase 1–P3 codebase was inspected across models, migrations, seed records, backend APIs, authentication, and React UI:

- **Models & Configuration Storage:** `CloudResource` (`backend/app/models/cloud_resource.py`) already stored simulated AWS-like JSON payloads in `configuration_json` for all 14 seeded resources across `S3_BUCKET`, `IAM_USER`, `IAM_POLICY`, `EC2_INSTANCE`, and `SECURITY_GROUP`.
- **Findings & Scans:** `SecurityFinding` and `ScanRun` previously held only Phase 1 seeded snapshot records (`SEEDED`), without rule identifiers (`rule_id`), detection origin (`SEEDED` vs `ENGINE`), re-detection timestamps (`last_detected_at`), rule evaluation counts, or per-scan finding event tracking.
- **Database Migrations:** `backend/migrations/` used Alembic with SQLite batch mode at revision `33d57488dca1` (`initial_phase1_schema`).
- **Authentication & CORS:** P1 CORS pinning (`http://127.0.0.1:5180`, `http://localhost:5180`) and P2 JWT Bearer verification (`Depends(get_current_user)`) were active across all data routers.

---

## 2. Resource Configuration Design

Implemented [`backend/app/engine/types.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/engine/types.py) and [`backend/app/engine/normalizer.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/engine/normalizer.py) to parse, validate, and normalize `configuration_json` safely across all 5 resource categories without assuming missing keys are secure:

- **S3 Bucket (`S3_BUCKET`):** Normalizes `public_access_blocked` / `public_access_block`, `acl`, `bucket_policy`, `encryption_enabled` / `encryption`, `versioning_enabled` / `versioning`, and `access_logging_enabled` / `server_access_logging`.
- **IAM User (`IAM_USER`):** Normalizes `mfa_enabled`, `access_key_age_days`, `permissions` / `attached_policies`, and `active`.
- **IAM Policy (`IAM_POLICY`):** Supports both seeded flat statements (`statement_effect`, `actions`, `resources`) and `policy_document.Statement` plus `wildcard_permissions` / `administrative_access` booleans.
- **EC2 Instance (`EC2_INSTANCE`):** Normalizes `imdsv2_required`, `ebs_encryption_enabled` / `ebs_encrypted`, `detailed_monitoring_enabled` / `detailed_monitoring`, and `attached_security_groups`.
- **Security Group (`SECURITY_GROUP`):** Parses `inbound_rules` / `ingress_rules` (`protocol`, `port`, `from_port`–`to_port`, `cidr` / `source_cidr` / `cidr_ipv6`) and classifies public internet CIDRs (`0.0.0.0/0`, `::/0`, global prefixes) vs private/internal networks (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, loopback, link-local) via Python's `ipaddress` module.
- **Safe Failure / `NOT_ASSESSED` Handling:** Empty JSON, malformed JSON, non-object configurations, unsupported resource types, or missing/invalid fields set normalized attributes to `None` with `validation_errors`, causing affected rules to return `NOT_ASSESSED` instead of falsely marking incomplete configs as `PASS`.

---

## 3. Security Rules Implemented (15 Rules)

Registered centrally in [`backend/app/engine/rules/registry.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/engine/rules/registry.py):

| Rule ID | Rule Name | Category | Resource Type | Severity | Risk Score |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `IAM-001` | Wildcard Administrative Policy Permissions | Identity & Access | `IAM_POLICY` | `CRITICAL` | `9.5` |
| `IAM-002` | IAM User MFA Enforcement | Identity & Access | `IAM_USER` | `HIGH` | `8.4` |
| `IAM-003` | Excessive IAM User Permissions | Identity & Access | `IAM_USER` | `HIGH` | `8.0` |
| `IAM-004` | IAM Access Key Rotation (>90 Days) | Identity & Access | `IAM_USER` | `HIGH` | `7.5` |
| `STO-001` | Public Storage Bucket Exposure | Storage Security | `S3_BUCKET` | `CRITICAL` | `9.6` |
| `STO-002` | Storage Bucket Encryption at Rest | Data Protection | `S3_BUCKET` | `HIGH` | `7.9` |
| `STO-003` | Storage Bucket Object Versioning | Storage Security | `S3_BUCKET` | `LOW` | `3.4` |
| `STO-004` | Storage Bucket Access Logging | Logging & Monitoring | `S3_BUCKET` | `MEDIUM` | `5.8` |
| `NET-001` | Unrestricted Public SSH Access (Port 22) | Network Security | `SECURITY_GROUP` | `CRITICAL` | `9.4` |
| `NET-002` | Unrestricted Public RDP Access (Port 3389) | Network Security | `SECURITY_GROUP` | `CRITICAL` | `9.3` |
| `NET-003` | Broad Public Inbound Port Range Exposure | Network Security | `SECURITY_GROUP` | `HIGH` | `8.2` |
| `CMP-001` | EC2 Instance Metadata Service v2 (IMDSv2) | Compute Hardening | `EC2_INSTANCE` | `MEDIUM` | `5.4` |
| `CMP-002` | EC2 EBS Volume Encryption | Data Protection | `EC2_INSTANCE` | `MEDIUM` | `6.1` |
| `CMP-003` | EC2 Detailed Monitoring Telemetry | Logging & Monitoring | `EC2_INSTANCE` | `LOW` | `2.6` |
| `LOG-001` | Resource Audit Logging Configuration | Logging & Monitoring | `ALL` | `HIGH` | `7.2` |

---

## 4. Rule Detection Logic

Each rule module returns a `RuleEvaluationResult` with explicit outcome `FAIL`, `PASS`, or `NOT_ASSESSED`, rule-specific evidence JSON tagged with `"simulated_environment": "LOCAL_SIMULATION"`, and actionable remediation guidance:

- **`iam_rules.py`:** Detects `Allow` statements with wildcard actions (`*`, `*:*`) on `*` resources (`IAM-001`), disabled MFA (`IAM-002`), excessive policies such as `AdministratorAccess` / `FullAccess` (`IAM-003`), and access keys aged `> 90` days (`IAM-004`).
- **`storage_rules.py`:** Detects disabled Block Public Access, public ACLs (`public-read`, `public-read-write`, `authenticated-read`), or public `*` bucket policies (`STO-001`); disabled server-side encryption (`STO-002`); suspended/disabled versioning (`STO-003`); and disabled server access logging (`STO-004`).
- **`network_rules.py`:** Evaluates parsed port ranges and CIDRs using `is_public_internet_cidr()`, detecting `0.0.0.0/0` or `::/0` exposure on TCP port `22` (`NET-001`), port `3389` (`NET-002`), and wide port spans (`>= 10` ports) or exposed DB/management ports (`NET-003`), while never flagging private RFC-1918 CIDRs (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`).
- **`compute_rules.py`:** Evaluates EC2 `imdsv2_required` (`CMP-001`), `ebs_encryption_enabled` (`CMP-002`), and `detailed_monitoring_enabled` (`CMP-003`). Missing attributes (such as `detailed_monitoring` omitted on `cg-sim-bastion-hardened`) return `NOT_ASSESSED`.
- **`logging_rules.py`:** Checks explicit `audit_logging_enabled` / `flow_logs_enabled` / `cloudtrail_enabled` / `audit_logs_enabled` flags (`LOG-001`) and returns `NOT_ASSESSED` when a resource does not expose that configuration property.

---

## 5. Assessment Execution Workflow

Implemented in [`backend/app/services/assessment_service.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/services/assessment_service.py):

1. Validates authenticated request (`current_user` from JWT) and selects eligible `LOCAL_SIMULATION` resources.
2. Creates and commits a `ScanRun` record with `scan_status="RUNNING"` and `scan_source="ASSESSMENT_ENGINE"`.
3. Normalizes each resource configuration (`normalize_resource_configuration`).
4. Selects enabled rules matching each resource's category plus global rules (`LOG-001`).
5. Evaluates each applicable rule, accumulating `total_rules_evaluated`, `not_assessed_count`, `PASS` pairs, and `FAIL` results.
6. Upserts/deduplicates `ENGINE` findings and records per-scan `ScanFindingEvent` entries.
7. Updates each assessed `CloudResource.security_status` (`MISCONFIGURED`, `NOT_ASSESSED`, or `SECURE`).
8. Finalizes the `ScanRun` (`COMPLETED`, totals, severity breakdown, `new/updated/resolved/not_assessed` counts, `summary_json` with `"LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION"`) and records an `ASSESSMENT_SCAN_COMPLETED` `AuditLog` entry atomically.
9. On unexpected exceptions, rolls back partial mutations, marks the `ScanRun` `FAILED` with `error_message` and `completed_at`, records `ASSESSMENT_SCAN_FAILED` in `AuditLog`, and never reports failure as success.

---

## 6. Finding Generation and Deduplication

- **Distinct Provenance:** All existing 12 demonstration findings preserve `source="SEEDED"` (`rule_id=None`) and are never resolved, modified, or overwritten by the engine.
- **Deduplication Key:** Engine findings enforce `source="ENGINE"` and a SQLite partial unique index on `(resource_id, rule_id) WHERE source = 'ENGINE' AND rule_id IS NOT NULL`, with deterministic `finding_code` format `CG-ENG-{rule_id}-{resource_id:03d}`.
- **Re-Detection:** Repeated scans match existing `(resource_id, rule_id, source='ENGINE')` rows, preserving `id`, `finding_code`, `detected_at` (first detected), and manual states (`IN_PROGRESS`, `ACCEPTED_RISK`), while updating `last_detected_at`, `evidence_json`, and recording `ScanFindingEvent(event_type="RE_DETECTED")`.
- **Auto-Resolution:** When a previously `FAIL`ing `(resource_id, rule_id)` subsequently evaluates as `PASS`, active (`OPEN` / `IN_PROGRESS`) `ENGINE` findings transition cleanly to `status="RESOLVED"` with `resolved_at` timestamp and `ScanFindingEvent(event_type="RESOLVED")`.

---

## 7. API Endpoints Added or Modified

All assessment endpoints require P2 JWT authentication (`Depends(get_current_user)`) and preserve P1 CORS:

- `POST /api/scans/assessment` *(new)* — Runs simulated security assessment (optionally filtered by `resource_type` / `cloud_account_id`) and returns `AssessmentRunResponse`.
- `GET /api/scans` *(updated)* — Returns `scan_source`, `total_rules_evaluated`, `new_findings_count`, `updated_findings_count`, `resolved_findings_count`, `not_assessed_count`, `error_message`, and `environment_notice`; adds `scan_source` filter.
- `GET /api/scans/{scan_id}` *(updated)* — Returns extended assessment summary metrics and event-linked findings (`DETECTED_NEW`, `RE_DETECTED`, `RESOLVED`, or `SEEDED_SNAPSHOT`).
- `GET /api/scans/{scan_id}/findings` *(new)* — Returns findings generated, re-detected, or resolved by `scan_id`.
- `GET /api/assessment/rules` *(new)* — Returns the 15 registered detection rules (`AssessmentRulesResponse`).
- `GET /api/assessment/summary` *(new)* — Returns latest engine assessment run status, counts, severity distribution, posture score, and seeded comparison (`AssessmentSummaryOut`).
- `GET /api/findings` & `GET /api/findings/{finding_id}` *(updated)* — Exposes `source`, `rule_id`, `last_detected_at`, and filters for `source` and `rule_id`.
- `GET /api/resources/{resource_id}` *(updated)* — Exposes `configuration_valid`, `validation_errors`, `environment_notice`, and finding `source`/`rule_id`.

---

## 8. Database Changes & Alembic Migration

Created revision [`9e84d8b96eb5_p4_assessment_engine_schema.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/migrations/versions/9e84d8b96eb5_p4_assessment_engine_schema.py) (`alembic upgrade head` applied non-destructively to `cloudguard.db`):

- **`scan_runs`:** Added `scan_source` (default `'SEEDED'`), `total_rules_evaluated`, `new_findings_count`, `updated_findings_count`, `resolved_findings_count`, `not_assessed_count`, `error_message`, and `summary_json`.
- **`security_findings`:** Added `source` (default `'SEEDED'`, check `'SEEDED' | 'ENGINE'`), `rule_id`, `last_detected_at`, and partial unique index `uq_security_findings_engine_resource_rule`.
- **`scan_finding_events` *(new table)*:** Tracks per-scan history `(scan_run_id, finding_id, event_type)` with cascade FKs and `uq_scan_finding_events_scan_finding`.

---

## 9. Frontend Integration

- **Dashboard ([`DashboardPage.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/pages/DashboardPage.tsx), [`RecentFindingsAndActivity.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/components/dashboard/RecentFindingsAndActivity.tsx)):** Added **Simulated Security Assessment Engine** summary panel showing status, last run time, resources/rules evaluated, new & active engine findings, C/H/M/L distribution, engine posture %, `LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION` badge, direct **Run Assessment** trigger, and `ENGINE`/`SEEDED` pills on recent findings.
- **Scan History & Rule Catalogue ([`ScanHistoryPage.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/pages/ScanHistoryPage.tsx)):** Added **Run Assessment** control with category scope selector, loading/success/error feedback, `Scan History` and `Assessment Rules (15)` tabs, and updated scan inspect dialog displaying rules checked, new/updated/resolved/not-assessed stats, and per-finding event tags.
- **Security Findings ([`FindingsPage.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/pages/FindingsPage.tsx), [`FindingDetailDialog.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/components/findings/FindingDetailDialog.tsx)):** Added **Source** (`ENGINE`/`SEEDED`) and **Rule ID** filters, source & rule badges, first/last detected timestamps, and rule evaluation evidence view.
- **Cloud Resources ([`ResourceDetailDialog.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/components/resources/ResourceDetailDialog.tsx)):** Added configuration validation indicator, `LOCAL_SIMULATION` indicator, and source/rule badges on linked findings.

---

## 10. Files Modified & Created

### Backend Created
- `backend/app/models/scan_finding_event.py`
- `backend/migrations/versions/9e84d8b96eb5_p4_assessment_engine_schema.py`
- `backend/app/engine/__init__.py`
- `backend/app/engine/types.py`
- `backend/app/engine/normalizer.py`
- `backend/app/engine/rules/__init__.py`
- `backend/app/engine/rules/helpers.py`
- `backend/app/engine/rules/iam_rules.py`
- `backend/app/engine/rules/storage_rules.py`
- `backend/app/engine/rules/network_rules.py`
- `backend/app/engine/rules/compute_rules.py`
- `backend/app/engine/rules/logging_rules.py`
- `backend/app/engine/rules/registry.py`
- `backend/app/services/assessment_service.py`
- `backend/app/schemas/assessment.py`
- `backend/app/api/routes/assessment.py`
- `backend/tests/__init__.py`
- `backend/tests/test_assessment_rules.py`
- `backend/tests/test_assessment_engine.py`

### Backend Modified
- `backend/app/models/scan_run.py`, `backend/app/models/security_finding.py`, `backend/app/models/__init__.py`
- `backend/app/schemas/scan.py`, `backend/app/schemas/finding.py`, `backend/app/schemas/resource.py`, `backend/app/schemas/dashboard.py`
- `backend/app/services/dashboard_service.py`
- `backend/app/api/routes/scans.py`, `backend/app/api/routes/findings.py`, `backend/app/api/routes/resources.py`, `backend/app/api/router.py`

### Frontend Modified
- `frontend/src/types/api.ts`, `frontend/src/services/api.ts`, `frontend/src/components/ui/badge.tsx`
- `frontend/src/components/dashboard/RecentFindingsAndActivity.tsx`, `frontend/src/components/findings/FindingDetailDialog.tsx`, `frontend/src/components/resources/ResourceDetailDialog.tsx`
- `frontend/src/pages/DashboardPage.tsx`, `frontend/src/pages/ScanHistoryPage.tsx`, `frontend/src/pages/FindingsPage.tsx`

---

## 11. Security, Rule & Regression Test Results

1. **Automated Rule & Engine Unit/Integration Suite (`cd backend; .\.venv\Scripts\python.exe -m unittest discover -s tests -v`):**
   - **19 / 19 tests PASSED in `1.519s`** (`OK`):
     - All 15 rules verified (`FAIL` with exact severity/evidence/recommendation on vulnerable config, `PASS` on secure config, `NOT_ASSESSED` on missing/malformed config, private RFC-1918 CIDR exclusion on `NET-001`–`NET-003`).
     - Verified repeated-scan deduplication (`15` new -> `0` new / `15` updated), auto-resolution upon config fix (`5` resolved), `SEEDED` preservation, `FAILED` status + audit log on mid-run exception, unauthenticated `401` enforcement, authenticated endpoints (`200`), and P1 CORS preflight (`200`).
2. **Frontend TypeScript & Build (`cd frontend; npm run typecheck` & `npm run build`):**
   - **PASS** (`tsc --noEmit` & `vite build` exited with code `0` in `13.39s`).
3. **Live Server & Browser End-to-End Verification (`verify_p4_live.py` against `127.0.0.1:8000` + `127.0.0.1:5180` + Headless Chrome):**
   - Unauthenticated `POST /api/scans/assessment`, `GET /api/assessment/rules`, `GET /api/assessment/summary`, `GET /api/scans/4/findings`: all **`401`**.
   - Authenticated `POST /api/scans/assessment` (`CG-ASSESS-001`): `14` simulated resources evaluated, `55` rule checks, `16` `ENGINE` findings detected (`new=16`, `not_assessed=15`).
   - Repeated `POST /api/scans/assessment` (`CG-ASSESS-002`): `new=0`, `updated=16` (zero duplicates); `12` `SEEDED` findings untouched (`28` total findings in SQLite: `12 SEEDED + 16 ENGINE`).
   - Live Headless Chrome DOM confirmed Dashboard engine summary + `LOCAL_SIMULATION`, Scan History + `Assessment Rules (15)` tab, Findings `ENGINE` / `SEEDED` badges, and Resource Detail `Config Validated` view.
4. **P1–P3 Regression Suite (`verify_p2_auth.py` + `GET /api/reports/overview` post-P4):**
   - **`ALL_SECURITY_TESTS_PASSED`**: P2 JWT login/validation/expiration/SQLi guards, P1 CORS allow (`5180`) & evil origin rejection (`400`), PBKDF2 password hashes intact, and P3 `/api/reports/overview` (`14` resources, `28` findings, `5` remediations, `6` scans -> `200`).

---

## 12. Remaining Limitations

- All resource configurations (`configuration_json`) and detections operate solely inside `LOCAL_SIMULATION` SQLite records; no live AWS, Azure, or GCP APIs (`boto3`), live IAM role assumption, or CVE/package vulnerability scanning are active.
- Enabling/disabling individual rules via persistent UI toggle is not exposed yet (all 15 rules default to `enabled=True` in the backend registry).

---

## 13. Instructions for Running & Demonstrating the Engine

1. **Ensure database migration is applied:**
   ```powershell
   cd backend; .\.venv\Scripts\alembic.exe upgrade head
   ```
2. **Start FastAPI Backend (port `8000`) & Vite Frontend (port `5180`):**
   ```powershell
   cd backend; .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
   cd frontend; npm run dev
   ```
3. **Demonstrate Assessment Engine:**
   - Open `http://127.0.0.1:5180`, sign in with `admin@cloudguard.local` / `CloudGuard@Demo1`.
   - Click **Run Assessment** on the Dashboard or **Scan History**, inspect the **Assessment Rules (15)** tab, inspect detected findings (`ENGINE`) vs baseline samples (`SEEDED`) in **Security Findings**, and inspect validated resource configurations in **Cloud Resources**.
