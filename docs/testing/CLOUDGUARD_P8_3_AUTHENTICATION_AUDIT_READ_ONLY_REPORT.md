# CLOUDGUARD – P8.3 READ-ONLY SECURITY AUDIT REPORT
## Authentication & Security Event Auditing

**Audit Date:** 2026-12-15  
**Scope:** Strictly read-only security audit of Authentication, Authorization, Security Event Auditing, and Frontend Integration (`LOCAL_SIMULATION` mode only; no live AWS, Azure, or GCP integrations).  
**Integrity Confirmation:** Zero source files, dependencies, SQLite schemas, or database records were edited during this audit.

---

## 1. Executive Summary

CloudGuard's P2 JWT authentication (`backend/app/core/security.py`, `backend/app/api/deps.py`, `backend/app/api/routes/auth.py`) and P8.1/P8.2 observability pipeline (`backend/app/services/observability_service.py`, `MonitoringPage.tsx`) establish solid foundations: every data API enforces `Depends(get_current_user)`, passwords use PBKDF2-HMAC-SHA256 (`120,000` iterations + random 16-byte salt), and `observability_service.py` already anticipates `"AUTH"` event classification (`lines 99–100`) and metadata redaction (`lines 29–38, 68–80`).

However, **runtime authentication & authorization auditing is currently not implemented**:
1. **Zero Auth Audit Events Emitted:** `POST /api/auth/demo-login` (success & failure), `POST /api/auth/logout`, expired/invalid JWT rejections, and unauthenticated `401` API access attempts emit **0** `AuditLog` records.
2. **Metadata Sanitization Gap on `/api/audit-logs`:** `observability_service.py` sanitizes `metadata_json`, whereas `GET /api/audit-logs` (`backend/app/api/routes/audit_logs.py:56,67`) returns unsanitized `safe_json_loads(log.metadata_json)`.
3. **Actor Misattribution When `user_id` Is `None`:** Multiple serializers (`audit_logs.py:61`, `observability_service.py:384`, `dashboard_service.py:208`) default `user_id=None` to `"System"`, which would mislabel unauthenticated/failed-login events as `"System"` activity.
4. **Hardcoded Header Notifications & Incomplete `AuditLogsPage` Filters:** `TopHeader.tsx` (`lines 108–163`) still renders 3 hardcoded static alerts rather than live `/api/monitoring/alerts` data, and `AuditLogsPage.tsx` (`lines 101–108`) omits `CLOUD_RESOURCE` and auth/user entity filters, `action`/`status` filters, and metadata inspection.
5. **No Deduplication or Flooding Guard:** Parallel frontend API calls with an expired JWT or repeated `401` probing would spam duplicate SQLite `audit_logs` rows if naive `401` logging were added without burst/coalescing controls.

---

## 2. Audit Area Findings

### 2.1 Authentication Event Logging

| Event Scenario | Current Behaviour | Status | File & Line References |
| --- | --- | --- | --- |
| **Successful Login** | Validates password via `verify_password()` and returns signed HS256 JWT (`create_access_token`). No `AuditLog` written. | **Missing** | `backend/app/api/routes/auth.py:30–52` |
| **Failed Login** | Unknown email, inactive user (`not user.is_active`), or wrong password raises uniform HTTP `401` (`"Invalid demonstration credentials..."`). No `AuditLog` written. | **Missing** | `backend/app/api/routes/auth.py:35–40` |
| **Logout** | Calls `Depends(get_current_user)` and returns detail string (`LogoutResponse`). No `AuditLog` written; `jti` claim (`security.py:61`) is never tracked/revoked server-side. Expired tokens calling `/logout` fail with `401` before reaching `logout()`. | **Missing / Partial** | `backend/app/api/routes/auth.py:61–64`; `backend/app/core/security.py:61` |
| **Invalid or Expired JWT** | `decode_access_token()` raises `TokenAuthenticationError` (expired, invalid signature, missing required claims `exp`/`sub`/`iat`/`type`, non-`access` type, non-numeric `sub`); `get_current_user()` raises HTTP `401` via `_unauthorized()`. No `AuditLog` written. | **Missing** | `backend/app/core/security.py:71–92`; `backend/app/api/deps.py:33–41` |
| **Unauthorized API Access** | Missing `Authorization` header, non-`Bearer` scheme, or empty bearer token causes `get_current_user()` to raise HTTP `401`. No `AuditLog` written. | **Missing** | `backend/app/api/deps.py:21–31` |

*Database Verification (Read-Only):* Inspecting `backend/cloudguard.db` confirms `23` total rows in `audit_logs` across `13` action types (`ASSESSMENT_SCAN_COMPLETED` x8, `REMEDIATION_APPROVED_SIMULATED` x2, `REMEDIATION_PROPOSED_SIMULATED` x2, `SETTINGS_PREFERENCES_UPDATED` x2, and 1 each of `DEMO_SESSION_INITIALIZED`, `AWS_CONNECTION_CHECK`, `FINDING_TRIAGED`, `REMEDIATION_APPROVED_PREVIEW`, `REMEDIATION_REJECTED_PREVIEW`, `REMEDIATION_SIMULATION_APPLIED`, `SCAN_RECORD_ARCHIVED`, `SIMULATED_RESOURCE_CONFIGURATION_UPDATED`, `SIMULATION_INVENTORY_LOADED`). **0** runtime authentication or authorization failure records exist.

---

### 2.2 Audit Log Quality

1. **Actor Identification (`backend/app/models/audit_log.py:12–14`, `audit_logs.py:61`, `observability_service.py:384`, `dashboard_service.py:208`):**
   - `AuditLog.user_id` is nullable (`ForeignKey("users.id", ondelete="SET NULL")`).
   - All three readers evaluate `log.user.full_name if log.user else "System"`. For unauthenticated requests, invalid JWTs, or failed logins with non-existent emails (`user_id=None`), those endpoints would falsely report `"System"` as the actor instead of `"Anonymous"` / `"Unauthenticated Client"` (or metadata-derived `actor_label`).
2. **Event Timestamps (`audit_log.py:20–25`, `observability_service.py:50–55`):**
   - `created_at` defaults to `datetime.now(timezone.utc)`. Because SQLite drops timezone offsets, `observability_service.py` normalizes timestamps via `_as_utc()`, whereas `audit_logs.py:69` passes raw `log.created_at` to Pydantic. Normalizing consistently avoids mixed naive/aware timestamps on UI clients.
3. **Source IP & Request Context (`auth.py:31–64`, `deps.py:21–43`, `audit_log.py:8–27`):**
   - Neither `auth.py` nor `deps.py` inspects FastAPI's `Request` object. Source IP (`request.client.host`), `User-Agent`, HTTP method, and target path are not captured anywhere in `AuditLog` or its `metadata_json`.
   - Note: `X-Forwarded-For` must **not** be trusted unconditionally without configured trusted proxies, as clients can spoof it arbitrarily.
4. **Event Categories & Severity (`audit_log.py`, `schemas/audit_log.py:6–17`, `observability_service.py:83–101`):**
   - `AuditLog` has `action`, `entity_type`, `entity_id`, `description`, `metadata_json`, and `created_at`—no dedicated `severity` or `category` columns.
   - `observability_service.py:99–100` maps `"AUTH"`, `"LOGIN"`, or `"LOGOUT"` in `action` to `category="AUTH"` (`"HIGH"` if `"FAIL"` in `action`, else `"INFO"`). However, `UNAUTHORIZED_API_ACCESS` or `INVALID_TOKEN` would fall through to `("INFO", "SYSTEM")` (`line 101`) unless `_classify_audit_event` explicitly matches `UNAUTHORIZED`, `TOKEN`, or `AUTH_`.
   - `AuditLogOut` (`schemas/audit_log.py:6–17`) exposes `status` (`meta.get("status", "SUCCESS")`) but lacks `category` and `severity`.
5. **Metadata Sanitization & Sensitive Information Protection:**
   - **Discrepancy:** `observability_service.py:68–80` runs `_sanitize_metadata()` recursively, whereas `backend/app/api/routes/audit_logs.py:56,67` returns raw `safe_json_loads(log.metadata_json)` directly without redaction.
   - **Key-list & String-value Gaps:** `_SENSITIVE_KEY_PARTS` (`observability_service.py:29–38`) checks `password`, `secret`, `token`, `hash`, `authorization`, `cookie`, `api_key`, `private_key`, but omits `bearer`, `jwt`, `credential`, `passphrase`, `session_id`, and `x-api-key`. Furthermore, it does not redact sensitive values embedded inside strings (e.g., JWT pattern `eyJ...`, `Bearer <token>` in exception text/descriptions like `assessment_service.py:369`).
   - **Fragmented Audit Writers:** Seven `AuditLog(...)` instantiation sites exist across `assessment_service.py:323,364`, `remediation_guidance_service.py:691`, `remediations.py:206,287`, `resources.py:298`, and `settings.py:118`, with no shared helper guaranteeing sanitization, consistent metadata shape, or secret-stripping.

---

### 2.3 Frontend Integration

1. **Login & Logout Handling (`frontend/src/App.tsx:33–92`, `frontend/src/pages/LoginPage.tsx:22–48`, `frontend/src/services/api.ts:34–116`):**
   - Tokens are stored in `localStorage` (`rememberMe=true`) or `sessionStorage` (`rememberMe=false`) under `cloudguard_auth_token` (`api.ts:34,47–61`). Because tokens live in Web Storage, XSS protection remains essential (documented local-demo trade-off).
   - `LoginPage.tsx:24–25` pre-populates `admin@cloudguard.local` / `CloudGuard@Demo1` for local evaluation convenience.
   - `App.tsx:83–92` (`handleLogout`) clears client token immediately and fires `void api.logout().catch(...)`. If a token is already expired on click, `POST /api/auth/logout` returns `401`, which would look like a rejected request rather than a user-initiated expired-session sign-out unless handled cleanly.
   - `api.ts:108–111` cleanly intercepts HTTP `401` (excluding `/auth/demo-login`), clears storage, and triggers `unauthorizedHandler` in `App.tsx:39–41` to redirect to `/login`.
2. **Audit Logs Page (`frontend/src/pages/AuditLogsPage.tsx:17–198`):**
   - Entity Type filter (`lines 101–108`) omits `CLOUD_RESOURCE` (used by P4 config editor) and has no `AUTHENTICATION` / `AUTH_SESSION` entity option.
   - Does not expose an `action` filter control (despite `GET /api/audit-logs?action=...` existing in `audit_logs.py:23` and `api.ts:303`), has no `status` filter (`SUCCESS` / `FAILED` / `DENIED`), and provides no metadata inspection modal.
   - Header subtitle (`lines 64–66`) references only Phase 1 seeded events (`"seeded workspace initializations, triage updates, and preview reviews"`).
3. **Monitoring Page (`frontend/src/pages/MonitoringPage.tsx:485–688`):**
   - Event Timeline already includes `<option value="AUTH">Auth</option>` (`line 652`), ready to display `AUTH` events once emitted by the backend.
   - Active Security Alerts (`observability_service.py:171–342`, `MonitoringPage.tsx:519–524`) do not yet generate or filter authentication security alerts (e.g., repeated failed login threshold or repeated invalid-token/unauthorized access spikes).
4. **Notification Bell Integration (`frontend/src/components/layout/TopHeader.tsx:107–163`):**
   - **Hardcoded placeholder:** Renders `"Simulation Notifications"` / `"3 Sample Alerts"` (`CG-SIM-001`, `"2 remediation preview actions"`, `"Phase 1 Local Mode Active"`). It is not connected to `/api/monitoring/alerts` or auth security alerts and contradicts current SQLite state.

---

### 2.4 Security Checks

| Check | Audit Result | Notes / Evidence |
| --- | --- | --- |
| **No plaintext passwords, JWTs, secrets, or `Authorization` headers logged** | **PASS (currently) / AT-RISK on expansion** | Current callers do not log auth secrets. Central sanitization must run **before persistence** (`AuditLog` creation) AND on read in `audit_logs.py`, plus scrub `Bearer <...>` / `eyJ...` patterns and strip query strings from logged URLs. |
| **No user-enumeration or sensitive auth detail leakage** | **PASS** | `auth.py:36–40` returns identical HTTP `401` detail regardless of bad email, inactive account, or bad password. `health.py:12–28` exposes no user/token/audit details. `UserOut` (`schemas/common.py:30–36`) excludes `password_hash`. |
| **All protected API routes authenticated** | **PASS** | Verified `Depends(get_current_user)` on all 12 protected routers (`assessment`, `audit_logs`, `auth /me & /logout`, `compliance`, `dashboard`, `findings`, `monitoring`, `remediations`, `reports`, `resources`, `scans`, `settings`); only `/api/health` and `/api/auth/demo-login` are public (`backend/app/api/router.py`). |
| **Duplicate event generation & log flooding** | **HIGH RISK if naively implemented** | Multi-widget pages (`DashboardPage`, `MonitoringPage`, `CompliancePage`) + `PreferencesContext` (`PreferencesContext.tsx:57`) + `/auth/me` (`App.tsx:55`) fire multiple concurrent API requests. An expired JWT or `401` scanner without short-window coalescing/rate-limiting would flood SQLite `audit_logs` with duplicate `401` rows. |
| **Consistency between auth state & audit records** | **INCONSISTENT** | `seed.py` seeds `DEMO_SESSION_INITIALIZED`, `observability_service.py` & `MonitoringPage.tsx` define `AUTH` filtering, yet runtime `login`/`logout`/`401` leave zero trace in `audit_logs`. Ephemeral fallback `JWT_SECRET_KEY` (`config.py:25`) invalidates existing browser tokens on backend restart, triggering `401` on `/auth/me` unless `.env` configures a persistent dev key. |

---

## 3. Prioritized Recommendations

### P1 – Critical Security & Audit Foundations
1. **Centralized, Sanitized Audit Service (`backend/app/services/audit_service.py`):**
   - Single reusable `record_audit_event()` helper used by auth routes, `get_current_user` (bounded), and existing audit callers.
   - Pre-persistence metadata sanitization (extending `_SENSITIVE_KEY_PARTS` with `bearer`, `jwt`, `credential`, `passphrase`, `session`, `auth_header`, `x-api-key`) plus regex scrubbing for `Bearer ...` and `eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+` in descriptions/strings.
   - Also apply sanitization in `GET /api/audit-logs` (`audit_logs.py:56`) to close the read-path leak gap.
2. **Authentication Lifecycle Auditing (`backend/app/api/routes/auth.py`):**
   - Emit `AUTH_LOGIN_SUCCESS` (`entity_type="AUTH_SESSION"`, `status="SUCCESS"`) with `user_id`, email, role, client IP (`request.client.host`), and safe `User-Agent` summary (truncated). Never log passwords or JWTs.
   - Emit `AUTH_LOGIN_FAILED` (`entity_type="AUTH_SESSION"`, `status="FAILED"`) with masked/normalized attempted email (`attempted_email` without revealing account existence in HTTP responses), failure reason (`INVALID_CREDENTIALS` / `INACTIVE_ACCOUNT` stored internally or generic `AUTH_REJECTED`), and client IP.
   - Emit `AUTH_LOGOUT` (`entity_type="AUTH_SESSION"`, `status="SUCCESS"`) on `POST /api/auth/logout`.
3. **Invalid / Expired JWT & Unauthorized Access Auditing with Deduplication (`backend/app/api/deps.py`):**
   - Emit bounded `AUTH_TOKEN_EXPIRED`, `AUTH_TOKEN_INVALID`, and `AUTH_UNAUTHORIZED_ACCESS` events (capturing HTTP method, normalized path without query string, failure code, and client IP).
   - **Coalescing / Anti-Flood Control:** Deduplicate identical `(action, client_ip, path)` failures within a short cooldown window (e.g., `30s`, keeping an in-memory bounded cache keyed cleanly, or tracking burst count) so parallel React requests on an expired token or `401` fuzzing cannot flood SQLite.
4. **Fix Anonymous Actor Attribution:**
   - Replace `log.user.full_name if log.user else "System"` in `audit_logs.py:61`, `observability_service.py:384`, and `dashboard_service.py:208` with explicit handling: use `meta.get("actor_label")` (e.g., `"Unauthenticated Client"` / `"Failed Login Attempt"`) when `user_id is None`, reserving `"System"` strictly for genuine system/seeded events.

### P2 – Observability, Alerting & UI Alignment
5. **Authentication Anomaly Alerts (`observability_service.py` + `MonitoringPage.tsx`):**
   - Generate `AUTH_ALERT` / `AUTH_SECURITY` active alerts when failed login attempts (e.g., `>= 3` within 15 minutes) or repeated invalid/unauthorized access bursts occur in SQLite.
   - Update `_classify_audit_event()` (`observability_service.py:99–100`) to capture `UNAUTHORIZED` / `TOKEN` actions under `"AUTH"` with `HIGH` (failed/invalid/unauthorized) or `INFO` (login/logout/expired `/auth/me`) severity.
6. **Live TopHeader Notification Bell (`TopHeader.tsx`):**
   - Replace the hardcoded `"3 Sample Alerts"` stub (`lines 122–162`) with live alerts fetched from `GET /api/monitoring/alerts`, showing real alert count badge, severity styling, and navigation links to `/monitoring`, `/findings`, or `/audit-logs`.
7. **Enhance `AuditLogsPage.tsx` & `AuditLog` API Filtering:**
   - Add `CLOUD_RESOURCE` and `AUTH_SESSION` to Entity Type filter; add `action` and `status` filters; add an event metadata inspection modal (matching `MonitoringPage.tsx` sanitized details view).

### P3 – Session Hardening & Polish (Local Simulation Appropriate)
8. **Optional Server-Side Token Revocation on Logout:**
   - Because `create_access_token()` (`security.py:61`) already embeds a unique `jti`, an optional lightweight `revoked_tokens` SQLite table or bounded in-memory revocation set checked in `decode_access_token()`/`get_current_user()` would prevent reuse of a logged-out JWT before its 60-minute expiry.
9. **Login Request Validation & Environment Hygiene:**
   - Add length constraints (`min_length`/`max_length`) on `DemoLoginRequest` (`schemas/common.py:25–27`) to reject oversized payload hashing DoS (PBKDF2 on multi-MB passwords), and ensure `backend/.env.example` documents setting a persistent local `JWT_SECRET_KEY` in development so server restarts do not spuriously invalidate tabs.

---

## 4. Proposed P8.3 Implementation Plan

1. **Step 1 – Central Audit & Sanitization Service:**
   - Create `backend/app/services/audit_service.py` with recursive metadata key + regex value redaction, burst/duplicate coalescing for `401` events, request IP/UA extraction (without blindly trusting spoofable proxy headers), and `record_audit_event()`.
   - Update `backend/app/api/routes/audit_logs.py` to sanitize `metadata` on read, support optional `status` filter, and resolve anonymous actors cleanly.
2. **Step 2 – Instrument Auth & Dependency Guard:**
   - Update `backend/app/api/routes/auth.py` (`demo_login`, `logout`) to emit `AUTH_LOGIN_SUCCESS`, `AUTH_LOGIN_FAILED`, and `AUTH_LOGOUT`.
   - Update `backend/app/api/deps.py` (`get_current_user`) to emit deduplicated `AUTH_TOKEN_EXPIRED`, `AUTH_TOKEN_INVALID`, and `AUTH_UNAUTHORIZED_ACCESS` events via `audit_service.py`.
3. **Step 3 – Observability & Auth Alert Integration:**
   - Update `backend/app/services/observability_service.py` (`_classify_audit_event`, `list_active_alerts`, `list_security_events`) and `backend/app/services/dashboard_service.py` (actor fallback fix + sanitized metadata).
4. **Step 4 – Frontend Integration:**
   - Update `frontend/src/components/layout/TopHeader.tsx` to display live alerts from `/api/monitoring/alerts` (including auth security alerts).
   - Update `frontend/src/pages/AuditLogsPage.tsx` (`CLOUD_RESOURCE`, `AUTH_SESSION`, `action`/`status` filters, metadata inspect dialog).
   - Update `frontend/src/pages/MonitoringPage.tsx` alert category filter (`AUTH_SECURITY`) if new alert category is added.
   - Verify `App.tsx` / `LoginPage.tsx` logout & expired-session flows work smoothly without duplicate logs.
5. **Step 5 – Automated & Browser Verification:**
   - Add `backend/tests/test_auth_audit.py` and run full `unittest`, `npm run typecheck`, `npm run build`, and headless Chrome verification.

---

## 5. Recommended Test Cases for P8.3 Implementation

| # | Test Case | Expected Verification |
| --- | --- | --- |
| 1 | **Successful Login Auditing** | `POST /api/auth/demo-login` with valid credentials creates `AUTH_LOGIN_SUCCESS` (`entity_type="AUTH_SESSION"`, `user_id` set, `status="SUCCESS"`); payload & audit row contain **zero** password/JWT/hash values. |
| 2 | **Failed Login (Bad Password & Unknown Email)** | Wrong password and unknown email return identical HTTP `401`, emit `AUTH_LOGIN_FAILED` (`HIGH` in Monitoring), attribute actor as unauthenticated/failed login (not `"System"`), and never log the submitted password. |
| 3 | **Authenticated Logout** | `POST /api/auth/logout` with valid Bearer JWT returns HTTP `200` and records `AUTH_LOGOUT` (`INFO`, `user_id` set). |
| 4 | **Invalid & Expired JWT Auditing** | Tampered signature or expired `exp` returns HTTP `401` and records `AUTH_TOKEN_INVALID` / `AUTH_TOKEN_EXPIRED` without leaking raw JWT strings or `Authorization` headers. |
| 5 | **Unauthorized API Access & Deduplication** | Unauthenticated `GET /api/resources` returns HTTP `401` and logs `AUTH_UNAUTHORIZED_ACCESS`; 5 rapid parallel unauthenticated `401` calls from the same client/path within the cooldown window coalesce without flooding `audit_logs`. |
| 6 | **Metadata Sanitization on Both Read Endpoints** | Injecting synthetic sensitive keys (`password`, `jwt_token`, `authorization`, `secret`, `bearer`) into `AuditLog.metadata_json` is stripped on **both** `GET /api/audit-logs` and `GET /api/monitoring/events`. |
| 7 | **Auth Alert Threshold** | Triggering multiple consecutive `AUTH_LOGIN_FAILED` events surfaces a live auth alert in `GET /api/monitoring/alerts`, `/monitoring`, and `TopHeader` notifications bell. |
| 8 | **Frontend E2E & P1–P8.2 Regression** | `AuditLogsPage` displays `AUTH` & `CLOUD_RESOURCE` logs with working filters + inspect dialog; `MonitoringPage` filters `category=AUTH`; `TopHeader` notification bell reflects live alerts; Light/Dark themes and all P1–P8.2 tests pass. |

---

## 6. Read-Only Audit Confirmation
All findings above were verified directly from source inspection and a read-only SQLite inspection of `backend/cloudguard.db`. **No source files, packages, migrations, or database records were modified. Stopping here pending approval to implement P8.3.**
