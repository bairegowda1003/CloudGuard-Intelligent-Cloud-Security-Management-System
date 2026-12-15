# CLOUDGUARD – P8.3.2 AUTHENTICATION ACTOR ATTRIBUTION FIX REPORT

**Scope:** Backend authentication audit actor attribution (`LOCAL_SIMULATION` only)  
**Date:** 2026-12-15  
**Mode:** `LOCAL_SIMULATION` (No frontend UI changes, no database schema/data edits, no new packages)

---

## 1. Root Cause Summary

1. **Write-Time Attribution (`backend/app/api/routes/auth.py`):**
   - In `demo_login()`, failed authentication attempts for an existing email (`wrong password` or `inactive user`) previously recorded `user_id=user.id` and `actor_label=user.full_name`, attributing an unauthenticated client's `AUTH_LOGIN_FAILED` attempt to `"Aarav Nair (Demo Admin)"` instead of `"Unauthenticated Client"`.
2. **Read-Time Resolution (`backend/app/services/audit_service.py`):**
   - `resolve_audit_actor()` returned `user.full_name, user.email` whenever `log.user` was non-null, which caused preserved historical SQLite record `id=24` (`AUTH_LOGIN_FAILED`, `user_id=1`) to still render as `"Aarav Nair (Demo Admin)"`.

---

## 2. Files Modified & Implementation

- [auth.py](file:///c:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/api/routes/auth.py#L44-L59)
  - Updated `AUTH_LOGIN_FAILED` emission to always store `user_id=None` and `actor_label="Unauthenticated Client"` while preserving `"attempted_principal"` separately in sanitized metadata and keeping `AUTH_LOGIN_SUCCESS` / `AUTH_LOGOUT` user attribution unchanged.
  - Preserved identical HTTP `401` payloads across wrong password, unknown email, and inactive accounts.
- [audit_service.py](file:///c:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/services/audit_service.py#L166-L195)
  - Added `UNAUTHENTICATED_AUTH_ACTIONS` (`AUTH_LOGIN_FAILED`, `AUTH_TOKEN_INVALID`, `AUTH_TOKEN_EXPIRED`, `AUTH_UNAUTHORIZED_ACCESS`) and updated `resolve_audit_actor(..., action=...)` to consistently return `("Unauthenticated Client", None)` for those actions even when historical rows carry a non-null `user_id`.
- [audit_logs.py](file:///c:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/api/routes/audit_logs.py#L32-L37)
  - Passed `action=log.action` into `resolve_audit_actor()` in `_serialize_audit_log()`.
- [observability_service.py](file:///c:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/services/observability_service.py#L415-L420)
  - Passed `action=log.action` into `resolve_audit_actor()` in `list_security_events()`.
- [dashboard_service.py](file:///c:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/services/dashboard_service.py#L213-L218)
  - Passed `action=log.action` into `resolve_audit_actor()` in `get_dashboard_analytics()`.
- [test_auth_audit.py](file:///c:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/tests/test_auth_audit.py#L125-L152)
  - Updated `test_2_3_4` to assert `user_id=None`, `actor_label="Unauthenticated Client"`, and preserved `attempted_principal` for wrong password, unknown email, and inactive account logins (with zero passwords stored).
  - Added `test_15_historical_failed_login_normalizes_actor_across_endpoints_without_db_edit` verifying historical `AUTH_LOGIN_FAILED` normalization across `GET /api/audit-logs`, `GET /api/monitoring/events`, and `GET /api/dashboard/analytics` without altering SQLite records, alongside preserved authenticated attribution on `AUTH_LOGIN_SUCCESS` and `AUTH_LOGOUT`.

---

## 3. Verification & Database Preservation Results

| Check | Result | Details |
| --- | --- | --- |
| Full Backend Test Suite (`cd backend; .\.venv\Scripts\python.exe -m unittest discover -s tests -v`) | **PASS** | **Ran 49 tests in 8.155s — OK** (all P1–P8.3.2 suites + new `test_15`) |
| Read-Only SQLite Inspection (`backend/cloudguard.db`) | **PRESERVED** | `AUDIT_LOGS_TOTAL: 28`; historical row `id=24` (`user_id=1`, `AUTH_LOGIN_FAILED`, `admin@cloudguard.local`, `2026-12-15 13:12:41.293121`) preserved intact without modification or deletion |

---

## 4. Scope Confirmation
- Frontend UI, JWT issuance/responses, and database schemas were not modified.
- Stopped after fix and verification without starting **P8.3.3**.
