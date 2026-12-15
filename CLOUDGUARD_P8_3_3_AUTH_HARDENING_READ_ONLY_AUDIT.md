# CLOUDGUARD – P8.3.3 AUTHENTICATION HARDENING READ-ONLY SECURITY AUDIT

**Audit Date:** 2026-12-15  
**Scope:** Strictly read-only security audit of JWT authentication, session revocation, brute-force protection, input validation/request limits, password verification, security headers, CORS, and test coverage (`LOCAL_SIMULATION` mode only; no live cloud integrations).  
**Integrity Confirmation:** Zero source files, packages, SQLite schemas, or database records were modified during this audit.

---

## 1. Existing Protections

1. **JWT Signing, Validation & Claims Enforcement (`backend/app/core/security.py:44–99`, `backend/app/core/config.py:25–44`):**
   - Uses `PyJWT==2.10.1` (`requirements.txt:7`) with `HS256` (`config.py:26`) and 60-minute expiry (`ACCESS_TOKEN_EXPIRE_MINUTES = 60`, `config.py:27`).
   - `decode_access_token()` pins `algorithms=[settings.JWT_ALGORITHM]` (blocking `alg=none` and asymmetric confusion attacks), requires `["exp", "sub", "iat", "type"]` claims (`security.py:79`), checks `payload.get("type") == "access"` (`line 92`), and validates numeric `sub` (`lines 95–97`).
   - `create_access_token()` generates a 16-byte CSPRNG `jti` (`security.py:62`).
   - `config.py:25,36–44` loads `JWT_SECRET_KEY` from `backend/.env` / `.env` with a CSPRNG runtime fallback (`secrets.token_urlsafe(48)`) and validator rejecting keys `< 32` chars or `"replace-with-..."` placeholders.
2. **Password Hashing & Error Uniformity (`backend/app/core/security.py:21–41`, `backend/app/api/routes/auth.py:41–63`):**
   - Uses `hashlib.pbkdf2_hmac("sha256", ..., 120_000)` with a random 16-byte salt and constant-time `hmac.compare_digest()`.
   - `POST /api/auth/demo-login` returns identical HTTP `401` responses across unknown email, inactive account, and wrong password, and emits sanitized `AUTH_LOGIN_FAILED` / `AUTH_LOGIN_SUCCESS` / `AUTH_LOGOUT` audit events (`user_id=None`, `actor_label="Unauthenticated Client"` on failure).
3. **Route-Level Auth Guard & Failure Audit Coalescing (`backend/app/api/deps.py:15–132`, `backend/app/services/audit_service.py:185–224`):**
   - All 12 sensitive API routers enforce `Depends(get_current_user)` with `HTTPBearer(auto_error=False)` returning consistent HTTP `401` + `WWW-Authenticate: Bearer` headers.
   - Repeated `401` failure audit writes are coalesced per `(action, client_ip, normalized_path)` with a 30-second bounded cache (`1024` entries max).
4. **Strict CORS Configuration (`backend/app/main.py:21–27`, `backend/app/core/config.py:29–34`):**
   - Restricts `allow_origins` to `["http://127.0.0.1:5180", "http://localhost:5180"]`, `allow_methods` to `["GET", "POST", "OPTIONS"]`, and `allow_headers` to `["Content-Type", "Accept", "Authorization"]` (no wildcards).
5. **Existing Regression Coverage (`backend/tests/test_auth_audit.py`, `backend/tests/test_assessment_engine.py:328–385`):**
   - `49` passing backend tests verify CORS preflight (`OPTIONS /api/scans/assessment`), unauthenticated `401` rejection, expired/invalid JWT rejections, identical `401` login failures, and audit sanitization/actor attribution.

---

## 2. Security Gaps, Risks & Severity

| ID | Area | Finding / Security Gap | Severity | Evidence |
| --- | --- | --- | --- | --- |
| **G1** | Logout & Token Revocation | **Logged-out JWTs remain valid until `exp`:** `logout()` returns a message and writes `AUTH_LOGOUT`, but `jti` is never checked or revoked in `decode_access_token()` / `get_current_user()`. Any captured token continues working for up to 60 minutes after sign-out. | **High** | `auth.py:99–121`; `security.py:62,72–99`; `deps.py:67–132` |
| **G2** | Brute-Force Protection | **No login rate limiting:** `POST /api/auth/demo-login` permits unlimited consecutive failed authentication requests per IP/principal, enabling automated credential guessing and `120,000`-round PBKDF2 CPU exhaustion. | **High** | `auth.py:31–63` |
| **G3** | Input Validation & DoS | **Unbounded login payload strings & missing body-size cap:** `DemoLoginRequest` defines bare `email: str` and `password: str` without `min_length`/`max_length`. Multi-megabyte password inputs force PBKDF2 to hash arbitrary data; empty/whitespace passwords also reach DB/hash logic. | **Medium** | `schemas/common.py:25–27`; `security.py:30–41`; `main.py` |
| **G4** | Security Headers | **Missing HTTP security headers:** FastAPI responses omit `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and `Cache-Control: no-store` on authentication/sensitive endpoints. | **Medium** | `main.py:8–31` |
| **G5** | JWT Config Validation | **Unvalidated `JWT_ALGORITHM` & `ACCESS_TOKEN_EXPIRE_MINUTES`:** `config.py` accepts any algorithm string or arbitrary token expiry via `.env` without an HMAC allowlist or lifetime bounds check (`jti` is also not in `options["require"]`). | **Medium** | `config.py:26–27`; `security.py:79` |
| **G6** | Timing Side-Channel | **Short-circuit PBKDF2 skip on missing/inactive users:** `auth.py:43` skips `verify_password()` when `user is None` or `not user.is_active`, creating a measurable latency difference vs active accounts with wrong passwords. | **Low** | `auth.py:43` |
| **G7** | Attack Surface & CORS Detail | `/api/docs` and `/api/openapi.json` are unconditionally enabled (`main.py:17–18`), and `allow_credentials=True` (`main.py:24`) is enabled even though auth uses Bearer headers rather than cookies. | **Low** | `main.py:17–27` |

*(No existing tests cover logout token revocation, login rate limiting, oversized login payloads, security headers, JWT algorithm allowlist validation, or constant-time dummy password hashing.)*

---

## 3. Recommended Minimal Fixes

1. **In-Memory Bounded `jti` Token Revocation on Logout (`G1` — Zero DB Migration):**
   - Require `jti` in `decode_access_token()` (`options={"require": ["exp", "sub", "iat", "type", "jti"]}`).
   - Add a thread-safe, bounded, TTL-pruned in-memory `jti` denylist (`revoke_token(jti, exp)` / `is_token_revoked(jti)` + `clear_revoked_tokens_cache()` for tests) guarded by `threading.Lock()`.
   - Call `revoke_token(jti, exp)` inside `POST /api/auth/logout` (requiring token payload/claims or decoding the presented token) and reject revoked tokens inside `decode_access_token()` / `get_current_user()` with HTTP `401` and `AUTH_TOKEN_INVALID` (or `"TOKEN_REVOKED"` logged safely as `"AUTH_TOKEN_REVOKED"` / `"AUTH_TOKEN_INVALID"`).
   - *Note:* Explicitly document that this in-memory denylist resets on backend restart (appropriate alongside local simulation; persistent multi-worker revocation would require a future SQLite table).
2. **Sliding-Window Login Rate Limiter (`G2`):**
   - Implement a lightweight, thread-safe, bounded sliding-window rate limiter (per `client_ip` and `(client_ip, attempted_email)`, e.g., max `5` failed attempts within a `60s` window for `(ip, email)` or `15` per `60s` per `ip`, returning HTTP `429 Too Many Requests` with `Retry-After` header).
   - Only count **failed** attempts (or reset `(ip, email)` bucket on successful login), and coalesce `AUTH_LOGIN_RATE_LIMITED` audit logs via `should_coalesce_auth_failure()` so brute-force bursts cannot flood SQLite.
   - Provide `clear_login_rate_limits()` for unit tests.
3. **Login Input Bounds & Auth Request-Size Guard (`G3`):**
   - Constrain `DemoLoginRequest` in `schemas/common.py`: `email: str = Field(min_length=3, max_length=254)` (validated non-empty after strip and containing `@`) and `password: str = Field(min_length=1, max_length=256)` — rejecting oversized PBKDF2 DoS strings cleanly with HTTP `422`.
   - Add a compact request-size guard in middleware (e.g., reject `Content-Length > 65536` on `/api/auth/*` or `> 1_048_576` globally with HTTP `413 Payload Too Large`).
4. **HTTP Security Headers Middleware (`G4`):**
   - Add lightweight Starlette/FastAPI HTTP middleware in `main.py` setting:
     - `X-Content-Type-Options: nosniff`
     - `X-Frame-Options: DENY`
     - `Referrer-Policy: no-referrer`
     - `Permissions-Policy: camera=(), microphone=(), geolocation=()`
     - `Cache-Control: no-store` on `/api/auth/*` (and `Pragma: no-cache`)
     - `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'` on API JSON routes (excluding `/api/docs` & `/api/openapi.json` if Swagger UI remains enabled for local testing).
5. **JWT Config Validation (`G5`) & Dummy Hash Timing Equalization (`G6`):**
   - Add Pydantic validators in `config.py` restricting `JWT_ALGORITHM` to `{"HS256", "HS384", "HS512"}` and `ACCESS_TOKEN_EXPIRE_MINUTES` to `1 <= v <= 1440`.
   - Run a precomputed PBKDF2 dummy hash check (`verify_password(payload.password, _DUMMY_PASSWORD_HASH)`) in `demo_login()` when `user is None` or `not user.is_active` so active vs non-existent accounts execute comparable PBKDF2 work.

---

## 4. Exact Files Requiring Modification (Upon Approval)

| File | Planned Minimal Change |
| --- | --- |
| `backend/app/core/config.py` | Add validators for `JWT_ALGORITHM` allowlist (`HS256`/`HS384`/`HS512`) and `ACCESS_TOKEN_EXPIRE_MINUTES` bounds (`1..1440`). |
| `backend/app/core/security.py` | Add bounded thread-safe `jti` revocation denylist (`revoke_token`, `is_token_revoked`, `clear_revoked_tokens_cache`), require `jti` in `decode_access_token()`, and provide sliding-window login rate limiter + `_DUMMY_PASSWORD_HASH` helper (or separate `backend/app/core/rate_limit.py` if cleaner). |
| `backend/app/schemas/common.py` | Add `min_length`/`max_length` constraints and email trim validation on `DemoLoginRequest`. |
| `backend/app/api/deps.py` | Check `is_token_revoked(payload["jti"])` (returning HTTP `401` + recording coalesced failure event) and preserve `HTTP 401` headers/behavior. |
| `backend/app/api/routes/auth.py` | Enforce login rate limiter (returning `429` + `Retry-After` + coalesced audit event), run dummy `verify_password()` when user is missing/inactive, and call `revoke_token()` in `/api/auth/logout`. |
| `backend/app/main.py` | Add HTTP security headers + max auth payload size middleware while preserving existing P1 CORS middleware (`5180` origins, `GET/POST/OPTIONS`). |
| `backend/app/services/observability_service.py` / `audit_service.py` | Classify any `AUTH_LOGIN_RATE_LIMITED` / `AUTH_TOKEN_REVOKED` action under `category="AUTH"` (`HIGH`) and add `AUTH_TOKEN_REVOKED` to `UNAUTHENTICATED_AUTH_ACTIONS` if treated as rejected token reuse. |
| `backend/tests/test_auth_hardening.py` (new) | Dedicated unit & ASGI regression test suite for P8.3.3 hardening controls. |

*(No frontend files, SQLite schemas, Alembic migrations, or `requirements.txt` packages need modification.)*

---

## 5. Required Verification Tests (For P8.3.3 Implementation)

1. **Token Revocation on Logout:** Valid token works on `/api/auth/me`, `POST /api/auth/logout` succeeds (`200`) and logs `AUTH_LOGOUT`, and reusing the exact same JWT returns HTTP `401` (`"Authentication token has expired."` / `"Authentication token has been revoked."`) and logs rejection.
2. **JWT Algorithm & Claims Validation:** `Settings(JWT_ALGORITHM="none", ...)` raises `ValidationError`; tokens missing `jti` or signed with `alg=none`/wrong secret are rejected with HTTP `401`.
3. **Brute-Force Rate Limiting:** Exceeding the configured failed login threshold (e.g. `> 5` wrong-password attempts from the same IP/email within `60s`) returns HTTP `429` with `Retry-After`, logs coalesced `AUTH_LOGIN_RATE_LIMITED` (`HIGH` / `AUTH`), and does not execute PBKDF2 or leak secrets; successful login clears/resets the window.
4. **Input Validation & Size Limits:** Overlong password (`> 256` chars), overlong email (`> 254` chars), or empty/whitespace email is rejected (`422`) without invoking PBKDF2; oversized auth request body (`> 64 KB`) returns `413`.
5. **Timing & Error Uniformity:** Unknown email, inactive account, and wrong password all execute PBKDF2 and return identical HTTP `401` responses.
6. **Security Headers & CORS Preservation:** Verify `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Cache-Control: no-store` on `/api/auth/*`, and verify `OPTIONS` preflight for `http://127.0.0.1:5180` still returns `200` with `Access-Control-Allow-Origin`.
7. **Full Regression & DB Preservation:** All `49` existing P1–P8.3.2 tests pass alongside the new hardening tests, with `cloudguard.db` preserved untouched.

---

## 6. Read-Only Audit Confirmation
All findings were established via direct inspection of backend source files and tests. **No files, dependencies, schemas, or SQLite records were modified. Stopping here and awaiting approval before implementing P8.3.3.**
