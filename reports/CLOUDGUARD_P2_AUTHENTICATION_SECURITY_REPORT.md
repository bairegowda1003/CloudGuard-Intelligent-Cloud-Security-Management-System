# CloudGuard — P2 Authentication & Authorization Security Report

## 1. Security Issues Identified

Inspection of the Phase 1 codebase and prior audit findings identified the following server-side and client-side authentication gaps:

1. **Unauthenticated Protected Data Endpoints:** All data routers (`/api/dashboard/*`, `/api/resources/*`, `/api/findings/*`, `/api/scans`, `/api/remediations`, `/api/audit-logs`, `/api/settings`) previously served SQLite demonstration data without any FastAPI authentication dependency.
2. **Client-Side Only Session Trust:** `POST /api/auth/demo-login` verified credentials against SQLite and returned a plain `DemoUserOut` JSON object without issuing any signed token or server session. The React frontend stored `cloudguard_phase1_demo_user` in `localStorage`/`sessionStorage` and treated its presence as authenticated without server verification.
3. **No Token Signing, Expiration, or Verification:** There was no JWT signing library, secret-key configuration outside source code, token expiration enforcement (`exp`), `sub` validation, or `/api/auth/me` session verification route.
4. **CORS Header Allowlist Update Needed for Bearer Tokens:** P1 narrowed `CORS_ALLOW_HEADERS` to `["Content-Type", "Accept"]`, which needed `"Authorization"` added for cross-origin Bearer token requests from `http://127.0.0.1:5180` and `http://localhost:5180`.

---

## 2. Files Modified & Created

### Backend
- [`backend/requirements.txt`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/requirements.txt): Added `PyJWT==2.10.1`.
- [`backend/.env.example`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/.env.example) *(created)*: Safe development template documenting `JWT_SECRET_KEY`, `JWT_ALGORITHM=HS256`, and `ACCESS_TOKEN_EXPIRE_MINUTES=60` without committing secrets. (A local gitignored `backend/.env` holds the generated CSPRNG key for local development.)
- [`backend/app/core/config.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/core/config.py): Loaded `JWT_SECRET_KEY`, `JWT_ALGORITHM`, and `ACCESS_TOKEN_EXPIRE_MINUTES` via `SettingsConfigDict(env_file=...)`, added an ephemeral CSPRNG `default_factory` fallback (no hardcoded secret in source code) plus a length/placeholder validator, and updated `CORS_ALLOW_HEADERS` to `["Content-Type", "Accept", "Authorization"]` while preserving P1's exact origins (`http://127.0.0.1:5180`, `http://localhost:5180`) and methods (`GET`, `POST`, `OPTIONS`).
- [`backend/app/core/security.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/core/security.py): Preserved PBKDF2-HMAC-SHA256 (`pbkdf2_sha256`, 120,000 iterations, random 16-byte salt, constant-time `hmac.compare_digest`) password hashing and added `create_access_token()` and `decode_access_token()` using `PyJWT`.
- [`backend/app/api/deps.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/api/deps.py) *(created)*: Implemented `HTTPBearer(auto_error=False)` and `get_current_user()` returning HTTP `401` (`WWW-Authenticate: Bearer`) when the Bearer header is missing, malformed, expired, invalid, or maps to a missing/inactive SQLite user.
- [`backend/app/schemas/common.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/schemas/common.py): Added `AuthLoginResponse` (`access_token`, `token_type`, `expires_in`, `user`) and `LogoutResponse`.
- [`backend/app/api/routes/auth.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/api/routes/auth.py): Updated `POST /api/auth/demo-login` to issue signed JWTs (`AuthLoginResponse`), added protected `GET /api/auth/me`, and added protected `POST /api/auth/logout`. Never returns `password_hash`.
- Protected route modules (added `dependencies=[Depends(get_current_user)]` to each router):
  - [`backend/app/api/routes/dashboard.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/api/routes/dashboard.py)
  - [`backend/app/api/routes/resources.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/api/routes/resources.py)
  - [`backend/app/api/routes/findings.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/api/routes/findings.py)
  - [`backend/app/api/routes/scans.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/api/routes/scans.py)
  - [`backend/app/api/routes/remediations.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/api/routes/remediations.py)
  - [`backend/app/api/routes/audit_logs.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/api/routes/audit_logs.py)
  - [`backend/app/api/routes/settings.py`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/backend/app/api/routes/settings.py)

### Frontend
- [`frontend/src/types/api.ts`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/types/api.ts): Added `AuthLoginResponse` and `LogoutResponse`.
- [`frontend/src/services/api.ts`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/services/api.ts): Added token storage helpers (`cloudguard_auth_token`, clearing legacy `cloudguard_phase1_demo_user`), automatic `Authorization: Bearer <token>` header injection in `requestJson()`, HTTP `401` session invalidation callback (`setUnauthorizedHandler`), updated `demoLogin()`, and added `getCurrentUser()` and `logout()`.
- [`frontend/src/pages/LoginPage.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/pages/LoginPage.tsx): Updated login callback signature to pass `AuthLoginResponse` while preserving existing UI, validation, show/hide password, and error banner behavior.
- [`frontend/src/App.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/App.tsx): Replaced trusted client JSON storage with backend session verification (`GET /api/auth/me` on startup when a token exists), wired `setUnauthorizedHandler` to clear state and redirect unauthenticated/expired sessions to `/login`, and updated `handleLogout` to call `POST /api/auth/logout` best-effort and purge stored tokens.

---

## 3. Authentication Architecture

```text
[LoginPage] -- POST /api/auth/demo-login (email, password) --> [FastAPI Auth Route]
                                                                    |
                                                 verify PBKDF2-HMAC-SHA256 hash in SQLite
                                                 mint HS256 JWT (sub, email, role, iat, exp, jti)
                                                                    |
[App.tsx / api.ts] <-- { access_token, token_type, expires_in, user } --+
      |
      +-- Stores token only (localStorage if "Remember me", else sessionStorage)
      +-- On startup: verifies token via GET /api/auth/me before entering console
      +-- On every API request: sends "Authorization: Bearer <token>"
      +-- On any HTTP 401 (except login attempt): clears token + redirects to /login
                                                                    |
[Protected Routers] -- Depends(get_current_user) --> verify HS256 sig, exp, type="access", active DB user
```

---

## 4. Protected Endpoints vs. Public Endpoints

| Endpoint | Access | Enforcement |
| :--- | :--- | :--- |
| `GET /api/health` | **Public** | Deliberately open for health/DB readiness monitoring |
| `POST /api/auth/demo-login` | **Public** | Validates email + PBKDF2 password hash; returns `401` on invalid credentials |
| `GET /api/auth/me` | **Protected** | `Depends(get_current_user)` |
| `POST /api/auth/logout` | **Protected** | `Depends(get_current_user)` |
| `GET /api/dashboard/summary` | **Protected** | Router `Depends(get_current_user)` |
| `GET /api/dashboard/analytics` | **Protected** | Router `Depends(get_current_user)` |
| `GET /api/resources` | **Protected** | Router `Depends(get_current_user)` |
| `GET /api/resources/{resource_id}` | **Protected** | Router `Depends(get_current_user)` |
| `GET /api/findings` | **Protected** | Router `Depends(get_current_user)` |
| `GET /api/findings/{finding_id}` | **Protected** | Router `Depends(get_current_user)` |
| `GET /api/scans` | **Protected** | Router `Depends(get_current_user)` |
| `GET /api/remediations` | **Protected** | Router `Depends(get_current_user)` |
| `GET /api/audit-logs` | **Protected** | Router `Depends(get_current_user)` |
| `GET /api/settings` | **Protected** | Router `Depends(get_current_user)` |

---

## 5. Security Improvements

- **Server-Side Enforcement:** Protected routes cannot be accessed without a valid, unexpired JWT signed with `settings.JWT_SECRET_KEY` and mapped to an active user row in `users`.
- **Algorithm & Claim Hardening:** `decode_access_token()` pins `algorithms=["HS256"]` (blocking `alg=none` downgrade tokens) and requires `exp`, `sub`, `iat`, and `type == "access"`.
- **Consistent `401 Unauthorized` Responses:** `HTTPBearer(auto_error=False)` ensures missing, empty, or non-Bearer credentials return HTTP `401` rather than `403`.
- **Secret Hygiene:** `JWT_SECRET_KEY` is loaded from environment / gitignored `backend/.env` with no static secret committed to Python source files; `password_hash` is never serialized in any API schema.
- **SQL Injection Resistance Preserved:** All ORM queries (`User`, `CloudResource`, `SecurityFinding`, etc.) remain parameterized via SQLAlchemy.

---

## 6. Test Cases & Actual Executed Results

### A. Backend Security & Database Test Suite (`verify_p2_auth.py` + Edge-Case Script)

Executed against live FastAPI server on `http://127.0.0.1:8000`:

| Test Case | Expected | Actual Result |
| :--- | :---: | :--- |
| Public `GET /api/health` | `200` | `200` (`PASS`) |
| Unauthenticated `GET /api/auth/me` | `401` | `401` (`PASS`) |
| Unauthenticated `GET /api/dashboard/summary` | `401` | `401` (`PASS`) |
| Unauthenticated `GET /api/dashboard/analytics` | `401` | `401` (`PASS`) |
| Unauthenticated `GET /api/resources` & `/api/resources/1` | `401` | `401` (`PASS`) |
| Unauthenticated `GET /api/findings` & `/api/findings/1` | `401` | `401` (`PASS`) |
| Unauthenticated `GET /api/scans`, `/remediations`, `/audit-logs`, `/settings` | `401` | `401` (`PASS`) |
| Unauthenticated `POST /api/auth/logout` | `401` | `401` (`PASS`) |
| Spoofed header `X-User-Id: 1`, `Basic` scheme, empty `Bearer ` | `401` | `401` (`Authentication required.`) (`PASS`) |
| Invalid password login (`admin@cloudguard.local`) | `401` | `401` (`PASS`) |
| SQLi login attempt (`' OR 1=1 --`) | `401` | `401` (`PASS`) |
| Valid login (`admin@cloudguard.local`) | `200` + JWT | `200`, `token_len=280`, `expires_in=3600`, no `password_hash` (`PASS`) |
| Authenticated `GET` on all 11 protected routes + `POST /api/auth/logout` | `200` | All returned `200` without `password_hash` (`PASS`) |
| SQLi search (`GET /api/resources?search=' OR '1'='1`) | Safe `200` (`0` rows) | `200`, `matched=0` (`PASS`) |
| Invalid JWT (`garbage`, tampered signature, wrong secret, `alg=none`) | `401` | All returned `401` (`Invalid authentication token.`) (`PASS`) |
| Expired JWT (`exp` in past) | `401` | `401` (`Authentication token has expired.`) (`PASS`) |
| CORS `OPTIONS` (`127.0.0.1:5180` & `localhost:5180`, `Authorization`) | `200` + origin | `200` with exact `Access-Control-Allow-Origin` (`PASS`) |
| CORS `OPTIONS` unapproved origin (`https://evil.example.com`) | `400` | `400`, no `Access-Control-Allow-Origin` (`PASS`) |
| SQLite database integrity check | Untouched seed data + PBKDF2 hashes | `pbkdf2_sha256$` intact; `{users: 1, resources: 14, findings: 12, scans: 4, remediations: 5, audit_logs: 7}` (`PASS`) |

### B. Frontend Build, Typecheck & Vite Proxy Regression Tests

- `cd frontend; npm run typecheck` (`tsc --noEmit`): **PASS** (exit code `0`).
- `cd frontend; npm run build` (`tsc -b && vite build`): **PASS** (`dist/` built cleanly in `37.35s`, exit code `0`).
- Vite Dev Proxy verification against live `http://127.0.0.1:5180`:
  - SPA HTML routes `/`, `/welcome`, `/login`, `/dashboard` -> HTTP `200`.
  - Proxied `GET /api/health` -> HTTP `200`.
  - Proxied unauthenticated requests (`/api/auth/me`, `/api/dashboard/summary`, `/api/resources`, `/api/findings`, `/api/scans`, `/api/remediations`, `/api/audit-logs`, `/api/settings`) -> HTTP `401`.
  - Proxied `POST /api/auth/demo-login` -> HTTP `200` with JWT; subsequent Bearer-authenticated requests across all protected endpoints -> HTTP `200`.
- **Interactive Chrome DevTools Browser Test:** **NOT EXECUTED** (`ENOENT` on `C:\Users\BAIRE GOWDA\AppData\Local\Google\Chrome\User Data\DevToolsActivePort` because Chrome with remote debugging enabled was not running). Manual UI click-through in a browser should be done once Chrome is open.

---

## 7. Remaining Limitations & Security Considerations

1. **Browser Token Storage (`localStorage` / `sessionStorage`):** Tokens stored in Web Storage can be read by malicious JavaScript if an XSS vulnerability is ever introduced. In a future production hardening phase, migrate to `HttpOnly; Secure; SameSite=Lax` cookies with CSRF protection.
2. **Stateless JWT Logout:** `POST /api/auth/logout` notifies the backend and clears browser storage, but issued JWTs remain cryptographically valid until `exp` (`60` minutes) because no server-side revocation list/blocklist is implemented in SQLite yet.
3. **Single Role / Demo Account Model:** All authenticated endpoints currently enforce `is_active` user authentication (`get_current_user`). Fine-grained RBAC (e.g., `SECURITY_ADMIN` vs read-only analyst) and rate limiting on `/api/auth/demo-login` should be added in Phase 2+ alongside multi-user management and Phase 2 scanning/remediation mutations.

---

## 8. Instructions to Run the Application

1. **Backend configuration:** Ensure `backend/.env` exists (copied from `backend/.env.example` with a strong `JWT_SECRET_KEY`).
2. **Start FastAPI Backend (port `8000`):**
   ```powershell
   cd backend
   .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
   ```
3. **Start React Frontend (port `5180`):**
   ```powershell
   cd frontend
   npm run dev
   ```
4. **Access CloudGuard:** Open `http://127.0.0.1:5180`, click **Enter Console** / **Sign in**, and sign in with the local demonstration account (`admin@cloudguard.local` / `CloudGuard@Demo1`).
