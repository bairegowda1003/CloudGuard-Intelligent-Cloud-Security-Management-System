# CloudGuard – Final Security, Secret Exposure & Vulnerability Audit Report

**Audit Date:** 2026-12-19  
**Project:** CloudGuard – Intelligent Cloud Security Management System (`v1.0.0`)  
**Workspace:** `C:\Users\BAIRE GOWDA\Downloads\CLOUDGUARD`  
**Audit Mode:** Strictly **READ-ONLY** Inspection + Isolated In-Memory Non-Destructive Security Testing  
**Scope Boundary:** `LOCAL_SIMULATION` (`CLOUD_CONNECTION_STATUS=NOT_CONFIGURED`). Live AWS/Azure/GCP cloud environments were not targeted or tested because live cloud integrations do not exist in this release.

---

## 1. Executive Summary

CloudGuard demonstrates well-structured security engineering for a local academic/demonstration CSPM platform, particularly following P1 (CORS), P2 (JWT auth protection), P8.3.1–P8.3.2 (audit redaction and attribution), P8.3.3 (token revocation, rate limiting, timing protection, security headers), and P10 (`ENABLE_API_DOCS` toggle).

At the same time, CloudGuard is **not production-ready for internet-facing or multi-tenant deployment**. Its primary risks stem from intentional local-demo design choices (`admin@cloudguard.local` and its demo password embedded in frontend React code and compiled into `frontend/dist/assets/index-BbJ7PN8y.js`), Web Storage (`localStorage`/`sessionStorage`) JWT persistence, absence of RBAC role checks beyond authentication, single-process in-memory revocation/rate-limiting state, unencrypted local SQLite storage, plaintext loopback HTTP transport, and unpatched Python framework dependency versions (`starlette==0.41.3`, `fastapi==0.115.6`, `PyJWT==2.10.1`).

- **Overall Security Score:** **74 / 100** (Readiness: **Ready for controlled local/academic demonstration**; **Not ready for production/public hosting** without addressing Critical/High deployment controls).

---

## 2. Secret Exposure Results

### Summary of Workspace & Bundle Inspection
Across all Python, TypeScript, JSON, Markdown, `.env*`, and `frontend/dist/` artifacts:

| Category | Status | Evidence & Redacted Findings |
| :--- | :--- | :--- |
| **AWS / Azure / Cloud Keys** | Safe (`0` found) | Regex scan (`AKIA...`, private keys) returned zero real or leaked cloud keys. |
| **Private Keys / Certificates** | Safe (`0` found) | Only unit-test synthetic fixture `"private_key"` test string in `backend/tests/test_auth_audit.py:273`. |
| **Backend `JWT_SECRET_KEY` (`.env`)** | Protected locally | `backend/.env` exists locally (gitignored) with `JWT_SECRET_KEY=[REDACTED]` (`len=64`, non-placeholder). Not tracked in Git. |
| **`backend/.env.example`** | Safe placeholder | Contains `JWT_SECRET_KEY=[REDACTED]` (`len=50`, `placeholder=True`, `replace-with-*`), `JWT_ALGORITHM=HS256`, `ACCESS_TOKEN_EXPIRE_MINUTES=60`, `ENABLE_API_DOCS=true`. Rejected on startup by `config.py:47` if left unchanged. |
| **Fallback Secret Generation** | Protected | `backend/app/core/config.py:27` uses `secrets.token_urlsafe(48)` ephemeral CSPRNG fallback when `.env` is absent. |
| **Frontend `VITE_*` / Build Secrets** | **Exposed (Demo Creds)** | Zero backend `JWT_SECRET_KEY` or cloud keys in `frontend/src` or `frontend/dist`. **However**, `frontend/src/pages/LoginPage.tsx:24-25,203-204,234-241` hardcodes the demo email and password (`[REDACTED]`), and both strings are compiled verbatim into `frontend/dist/assets/index-BbJ7PN8y.js`. |
| **Backend Seed & Dummy Hash** | Documented / Safe | `backend/seed.py:38` hashes the documented local demo password (`[REDACTED]`); `backend/app/core/security.py:62` initializes `_DUMMY_PASSWORD_HASH` from a constant non-account string solely for PBKDF2 timing parity. |
| **Audit Logs (`cloudguard.db`)** | Safe (`0` leaks) | Read-only SQLite query across all `60` rows in `audit_logs` found `0` JWT literals (`eyJ...`), `0` `password_hash` strings, and `0` `Bearer ` strings. |

---

## 3. GitHub & Git History Security Results

Read-only inspection of all **48 commits** in repository history (`git rev-list --all`, `git ls-tree`, `git show`):
- **Historical Sensitive File Exposure:** `historical_sensitive_paths: []` — Neither `.env`, `*.db`, `*.sqlite*`, `.pem`, nor credential files were ever committed in any of the 48 historical commits.
- **`.gitignore` Verification:** Properly excludes `.env`, `.env.*` (with `!.env.example`), `*.db`, `*.sqlite`, `*.sqlite3`, `.venv/`, `node_modules/`, `frontend/dist/`, and `frontend/.vite/`.
- **Historical Patch Diff Hits:** `5` patch occurrences across `48` commits, all belonging to known codebase constructs (`c9736da` dummy timing hash in `security.py`, `a6325ca` unit-test fixture JWT in `tests/test_auth_audit.py`, and `9a220b9` intentional demo seed/login credentials in `seed.py` & `LoginPage.tsx`). No accidental production API keys or `.env` secrets exist in Git history.

---

## 4. Login Page & User Privacy Results

Inspected `frontend/src/pages/LoginPage.tsx`, `frontend/src/services/api.ts`, and `backend/app/api/routes/auth.py`:
- **Password Input & Transport:** `LoginPage.tsx:167` masks passwords (`type="password"`) by default with an optional user-triggered `Show password`/`Hide password` toggle (`line 176`). Credentials are sent exclusively via JSON body (`POST /api/auth/demo-login`, `api.ts:134-137`), never in URL query strings, and never written to `localStorage`/`sessionStorage` or `console.log`.
- **Account Enumeration Protection:** `auth.py:93-122` executes `verify_password_with_timing_protection()` (running 120,000 PBKDF2-HMAC-SHA256 iterations against `_DUMMY_PASSWORD_HASH` for unknown/inactive users) and returns an identical `401` message (`"Invalid demonstration credentials. Use the seeded local demo account."`).
- **Password Hash Leakage:** `DemoUserOut` (`schemas/common.py:45-52`) excludes `password_hash`; `/api/auth/demo-login` and `/api/auth/me` never return hashes.
- **JWT Client Storage (`XSS` Risk):** `api.ts:47-57` persists the JWT in `localStorage` by default (`LoginPage.tsx:27` sets `rememberMe = true`) or `sessionStorage`. Any successful XSS payload can read `localStorage.getItem("cloudguard_auth_token")` and hijack the active session until token expiry (`60` minutes) or logout.
- **Intentional Demo Exposure:** Hardcoded credentials in `LoginPage.tsx:24-25,203-204,234-241` are an intentional single-user convenience for `LOCAL_SIMULATION`, **not** an accidental secret commit; however, shipping them in a live/hosted JS bundle (`index-BbJ7PN8y.js`) grants immediate admin login to anyone with network access.
- **Logout & Replay:** `POST /api/auth/logout` (`auth.py:160-194`) revokes the token's `jti` in memory (`security.py:84-97`) and `api.ts:108-110` clears local storage on logout or `401`. Verified live token replay after logout returns `401`.

---

## 5. Backend Security Results

Inspected `backend/app/main.py`, `core/config.py`, `core/security.py`, `core/rate_limit.py`, `api/deps.py`, `services/audit_service.py`, and all `13` route modules (`31` FastAPI `APIRoute` endpoints):

| Security Control | Implementation & Evidence | Assessment |
| :--- | :--- | :--- |
| **Route Authentication** | `29/31` endpoints enforce `Depends(get_current_user)`; only `GET /api/health` and `POST /api/auth/demo-login` are public (`audit_backend_frontend.py` output). | Strong |
| **RBAC / Role Enforcement** | `get_current_user()` (`deps.py:67-142`) verifies `is_active` and JWT claims, **not** `user.role`. Admin-only mutations (`POST /api/resources/{id}/configuration`, `/api/scans/assessment`, `/api/remediations/*`, `/api/settings/preferences`) accept any active user role. | **Medium Gap** (latent until multi-user roles are introduced) |
| **JWT Signing & Validation** | `config.py:9,53-69` restricts `JWT_ALGORITHM` to `{HS256, HS384, HS512}` (default `HS256`) and expiry `1–1440` min; `security.py:146-160` mandates `exp, sub, iat, type, jti` and checks `is_token_revoked(jti)`. | Strong |
| **Brute-Force & Size Limits** | `rate_limit.py:50-120` enforces sliding-window limits (`5` failed attempts / `60s` -> `429` + `Retry-After`) using ephemeral HMAC-hashed keys (`request.client.host`, ignoring spoofable `X-Forwarded-For`). `main.py:10-79` enforces `16 KB` auth payload cap (`413`) including chunked bodies. | Strong for single worker; **Medium** limitation across multi-worker or proxy setups |
| **SQL Injection & Command Execution** | All queries use SQLAlchemy ORM with bound parameters; `5` `text()` calls (`health.py:16`, `settings.py:64`, `security_finding.py:32`, `observability_service.py:102,620`) use fixed static strings only. Zero `subprocess`, `os.system`, `eval`, `exec`, or dynamic file `open()` calls exist in `backend/app/`. | Strong |
| **CORS & Security Headers** | `main.py:166-172` allowlists `http://127.0.0.1:5180` and `http://localhost:5180` (`GET`, `POST`, `OPTIONS`). `SecurityHeadersMiddleware` (`main.py:97-145`) sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and `Cache-Control: no-store` on `/api/auth/*`. | Strong locally; missing `TrustedHostMiddleware`, `CSP`, and `HSTS` for production |
| **API Docs Exposure** | `config.py:25` defaults `ENABLE_API_DOCS = True` (controllable via `.env` to disable `/api/docs` & `/api/openapi.json` with `404`). | Acceptable in `LOCAL_SIMULATION`; disable in production |
| **Audit Sanitization** | `audit_service.py:32-95` scrubs 18 sensitive key fragments (`password`, `token`, `jwt`, `secret`, `cookie`, etc.) and embedded JWT/Bearer regexes before persistence and on read, strips query strings, and uses `Unauthenticated Client` for failed logins. | Strong |
| **Health Disclosure** | `/api/health` returns only 7 non-sensitive keys (`cloud_connection`, `database_connected`, `environment_mode`, `phase`, `service`, `status`, `version`). | Safe |

---

## 6. Frontend Security Results

Static analysis across all TypeScript/TSX files under `frontend/src/`:
- **XSS / Unsafe DOM Sinks:** `0` instances of `dangerouslySetInnerHTML`, `.innerHTML`, `eval()`, or `new Function()`. All text/JSON fields render through React's auto-escaped JSX.
- **Environment Variable Hygiene:** `0` `import.meta.env` secrets or keys referenced anywhere in `frontend/src/`.
- **Console Logging & URLs:** `0` `console.log`/`console.error` credential/token dumps; `0` URL query-parameter credential transmissions; `0` unsafe `target="_blank"` anchors without protection.
- **Route Guards:** `App.tsx` gates authenticated routes (`user ? ... : <Navigate to="/login" />`) strictly for UX, while the backend independently enforces JWT checks on all `29` private API endpoints (`401` on unauthorized access).
- **Plaintext Local Transport:** Frontend proxies `/api` over HTTP to `http://127.0.0.1:8000` (`vite.config.ts:16-20`). Safe for loopback demonstration; HTTPS/TLS is mandatory off-host.

---

## 7. Database Security Results

Read-only inspection of `backend/cloudguard.db` and `backend/app/database/session.py`:
- **Password Hashing:** `users.password_hash` stores salted `pbkdf2_sha256$<32-hex-salt>$<64-hex-digest>` (`111` chars, `120,000` iterations, `hmac.compare_digest` verification at `security.py:37-58`). Zero plaintext passwords stored. *(Hardening note: OWASP 2023+ recommends `600,000` iterations for PBKDF2-HMAC-SHA256).*
- **SQLite Integrity & Constraints:** `PRAGMA integrity_check` returned `ok`; `PRAGMA foreign_key_check` returned `[]` (`0` violations). SQLAlchemy registers `PRAGMA foreign_keys=ON` on every connection (`session.py:14-19`).
- **Sensitive Data in DB:** `audit_logs` (`60` rows) contains zero JWTs, `Bearer` strings, or password hashes. `cloud_accounts` and `cloud_resources` store simulated non-secret configurations (no real AWS access keys or secret keys).
- **File-Level Exposure:** `cloudguard.db` is unencrypted on disk (standard SQLite behavior) and excluded from Git by `.gitignore`. Anyone with host filesystem read access or unencrypted DB backups could read user emails, password hashes, and audit logs.

---

## 8. Dependency Security Results

- **Frontend (`npm audit --json`):** Audited `340` dependencies (`164` prod, `177` dev, `53` optional) — **`0` known vulnerabilities** (`critical: 0, high: 0, moderate: 0, low: 0, info: 0`).
- **Backend (`backend/requirements.txt` & `pip list`):**
  - Core pinned versions: `fastapi==0.115.6`, `starlette==0.41.3`, `PyJWT==2.10.1`, `SQLAlchemy==2.0.36`, `pydantic==2.10.4`, `pydantic-settings==2.7.1`, `alembic==1.14.0`, `uvicorn==0.34.0`.
  - `pip-audit` is not installed in `backend/.venv`, so automated local SCA matching did not run; external advisory checks note **Starlette `0.41.3`** sits prior to recent `Host` header validation (`CVE-2026-48710`) and multipart resource-limit (`CVE-2026-54282`) patches, and **PyJWT `2.10.1`** sits around `CVE-2024-53861` (`iss` claim handling) / header-nesting fixes (`CVE-2026-102265`). Note CloudGuard does not use `python-multipart` forms or `iss` claims, reducing immediate exploitability, yet patching `fastapi`/`starlette`/`PyJWT` is recommended.

---

## 9. OWASP Top 10 (2021) Mapping

| OWASP Category | Relevant CloudGuard Posture |
| :--- | :--- |
| **A01: Broken Access Control** | All `29` data/mutation routes require JWT auth (`401` enforced); however, **missing RBAC role checks** (`current_user.role`) and **lack of tenant/account scoping** represent latent risks if multi-user/multi-tenant support is added. |
| **A02: Cryptographic Failures** | Salted PBKDF2-HMAC-SHA256 (`120k` iters), strict `HS256/384/512` algorithm allowlist, random 48-byte CSPRNG fallback. Weaknesses: `120k` PBKDF2 iterations vs. OWASP `600k` target, plaintext HTTP on localhost, and unencrypted SQLite file at rest. |
| **A03: Injection** | Parameterized SQLAlchemy ORM across all queries; zero raw string-concatenated SQL, zero `subprocess`/`eval`, zero React `dangerouslySetInnerHTML`. Verified `' OR 1=1--` and `<script>alert(1)</script>` probes safely handled. |
| **A04: Insecure Design** | Intentional `LOCAL_SIMULATION` guardrails prevent live cloud mutations, duplicate pending proposals (`409`), and resolved-finding proposals (`409`). Intentional client-side demo credentials are unsuitable outside localhost. |
| **A05: Security Misconfiguration** | Security headers (`nosniff`, `DENY`, `Referrer-Policy`, `Permissions-Policy`, `no-store` on `/api/auth/*`) and strict CORS active. Gaps: `ENABLE_API_DOCS=True` default, no `TrustedHostMiddleware`, no `CSP`/`HSTS`. |
| **A06: Vulnerable & Outdated Components** | Frontend `npm audit`: `0` vulnerabilities. Backend `starlette==0.41.3` / `fastapi==0.115.6` / `PyJWT==2.10.1` require scheduled dependency updates for `CVE-2026-48710` & `CVE-2026-102265`. |
| **A07: Identification & Auth Failures** | Strong JWT `jti` revocation, timing parity (`_DUMMY_PASSWORD_HASH`), sliding-window `429` throttling, `16 KB` auth payload cap (`413`). Weaknesses: `localStorage` JWT storage (`XSS` token-theft exposure), hardcoded demo creds in `LoginPage.tsx`/JS bundle, in-memory state lost on restart. |
| **A08: Software & Data Integrity Failures** | Alembic schema migrations (`b7bc5b8572f2`), `PRAGMA foreign_keys=ON`, strict Pydantic validation on resource configuration updates (`422`/`400`), no `pickle`/`yaml.load` deserialization. |
| **A09: Security Logging & Monitoring Failures** | Comprehensive audit service with recursive credential/JWT redaction, query-string stripping, `Unauthenticated Client` attribution, and `30s` coalesced `401` flood protection. |
| **A10: SSRF** | Not applicable in current `LOCAL_SIMULATION` release (backend makes zero outbound HTTP/SDK requests; future live AWS/Azure connectors must enforce IMDS/private-IP egress guards). |

---

## 10. Runtime Test Results (Non-Destructive Isolated Probes)

Executed against FastAPI ASGI using an isolated in-memory SQLite database (`phase9_security_probe.py`) plus the full backend test suite (`python -m unittest discover -s tests -q`):

- **Automated Backend Suite (`unittest`):** **`57 / 57` passed** in `18.578s` (`OK`).
- **Unauthenticated Access (`14` private GET/POST routes probed):** All returned **`401 Unauthorized`**.
- **Invalid & Tampered JWTs (`malformed`, `alg=none`, tampered signature):** All returned **`401 Unauthorized`**.
- **Expired JWT (`exp` in past):** Returned **`401 Unauthorized`**.
- **Logout & Token Replay:** Login (`200`, `Cache-Control: no-store`) -> `GET /api/dashboard/summary` (`200`) -> `POST /api/auth/logout` (`200`) -> Replay same token (`401`, `"Authentication token has been revoked."`).
- **Rate Limiting & Payload Size:** `5` wrong-password logins (`401`), `6th` attempt throttled (`429`, `Retry-After: 60`); malformed login JSON (`422`); oversized `>16 KB` auth body (`413`).
- **Injection & Non-Existent Resource Probes:** `' OR 1=1--` and `<script>alert(1)</script>` searches returned clean `200` empty results without SQL errors; `/api/resources/999999` and `/api/findings/999999` returned clean `404`.
- **CORS Preflight & Headers:** Allowed origin `http://127.0.0.1:5180` -> `200` (`Access-Control-Allow-Origin` echoed); untrusted origin `https://evil.example.com` -> `400` (`Access-Control-Allow-Origin` absent); `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy` verified on responses.

---

## 11. Vulnerability Register

| ID | Severity | Component | Finding | Evidence | Impact | Recommendation | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CG-SEC-01** | **High** *(Prod)* / **Informational** *(Local Demo)* | Frontend Login & Seed (`LoginPage.tsx`, `dist/`) | Demo administrator email and password are hardcoded in frontend JSX (`LoginPage.tsx:24-25,203-204,234-241`) and compiled into `frontend/dist/assets/index-BbJ7PN8y.js`. | Direct file read + `audit_backend_frontend.py` bundle check (`demo_password_in_bundle=True`). | Any visitor who can reach the frontend on a shared/public network obtains valid `SECURITY_ADMIN` credentials. | Gate demo autofill behind `import.meta.env.DEV` or a backend `LOCAL_SIMULATION` flag and remove hardcoded credentials before any non-local deployment. | **Confirmed** |
| **CG-SEC-02** | **Medium** | Frontend Auth Storage (`api.ts`) | Bearer JWT stored in `localStorage` (default `rememberMe=true`) and `sessionStorage`. | `frontend/src/services/api.ts:47-57`, `LoginPage.tsx:27`. | If an XSS flaw is introduced (or a malicious browser extension runs), scripts can read and exfiltrate the JWT. | Move authentication tokens to `HttpOnly`, `Secure`, `SameSite=Lax/Strict` cookies served over HTTPS. | **Confirmed** |
| **CG-SEC-03** | **Medium** | Backend Authorization (`deps.py`, routes) | Protected endpoints verify authentication (`get_current_user`) but never enforce `current_user.role` (RBAC) or per-tenant ownership. | `backend/app/api/deps.py:67-142`; `resources.py`, `remediations.py`, `settings.py`. | Low impact with single seeded `SECURITY_ADMIN`; high privilege-escalation/IDOR risk if non-admin or multi-tenant users are added. | Introduce a `require_roles("SECURITY_ADMIN")` dependency on mutating routes and filter queries by account/tenant scope. | **Confirmed** |
| **CG-SEC-04** | **Medium** | Backend Auth Stores (`security.py`, `rate_limit.py`) | JWT revocation denylist and sliding-window login rate limits are in-memory per Python process; rate limiter relies solely on `request.client.host`. | `security.py:25`, `rate_limit.py:25-26`, `audit_service.py:60`. | Restarting Uvicorn clears revoked tokens and rate limits; multi-worker deployment bypasses revocation and throttling; reverse proxy collapses all client IPs. | Back revocation and rate limiting with Redis or SQLite in multi-worker/production deployments, and handle trusted reverse-proxy headers carefully. | **Confirmed** |
| **CG-SEC-05** | **Medium** | Python Dependencies (`requirements.txt`) | Pinned `starlette==0.41.3`, `fastapi==0.115.6`, `PyJWT==2.10.1` precede recent security patches (`CVE-2026-48710`, `CVE-2026-54282`, `CVE-2026-102265`); no local `pip-audit` installed. | `backend/requirements.txt`, `pip list`, web advisory search. | Potential host-header validation bypass (`BadHost`) or header-parsing DoS if exposed directly to untrusted network traffic. | Upgrade `fastapi`, `starlette`, and `PyJWT` to latest patched versions and add `pip-audit` / Dependabot to CI. | **Potential** |
| **CG-SEC-06** | **Low** | HTTP Middleware (`main.py`, `config.py`) | Missing `TrustedHostMiddleware`, `Content-Security-Policy` (CSP), and HTTPS/HSTS; `ENABLE_API_DOCS` defaults to `True`. | `backend/app/main.py:97-176`, `config.py:25`. | Lack of defense-in-depth against host-header attacks, XSS (`CSP`), sniffing on HTTP (`HSTS`), and unauthenticated OpenAPI schema inspection. | Add `TrustedHostMiddleware`, strict `CSP` + `HSTS` at reverse proxy/TLS terminator, and set `ENABLE_API_DOCS=false` outside local dev. | **Confirmed** |
| **CG-SEC-07** | **Low** | Password Hashing & DB (`security.py`, SQLite) | PBKDF2-HMAC-SHA256 uses `120,000` iterations (below OWASP 2023+ `600,000` recommendation), and `cloudguard.db` is unencrypted on disk. | `security.py:41,55`; SQLite read-only check. | Slightly lower resistance to offline brute-force if `cloudguard.db` or backups are compromised. | Increase PBKDF2 work factor to `600,000` (or migrate to Argon2id) and encrypt production databases/backups at rest. | **Confirmed** |

---

## 12. Final Security Score: **74 / 100**

- **Major Strengths:** Clean Git history (`0` leaked secrets/DBs across `48` commits), strong authentication enforcement (`29/31` endpoints gated), genuine `jti` revocation, timing-safe PBKDF2 verification, sliding-window rate limits, chunked body-size limits (`413`), parameterised ORM SQL queries, zero React XSS sinks, zero `npm audit` CVEs, and comprehensive secret redaction in audit logs.
- **Major Weaknesses / Score Deductions:** Client-bundled demo credentials (`-8`), Web Storage JWT storage (`-5`), absent RBAC/tenant checks (`-5`), volatile single-process auth/rate-limit stores (`-4`), unpatched Starlette/PyJWT dependency versions (`-2`), and missing Host/CSP/TLS production hardening (`-2`).

---

## 13. Remediation Roadmap (Prioritized)

### Immediate / Before Any Non-Local Exposure (High / Critical Deployment Blockers)
1. **Remove Client-Bundled Credentials (`CG-SEC-01`):** Gate demo autofill/hints behind an explicit dev-only toggle or remove hardcoded demo password from `LoginPage.tsx` and require unique per-deployment admin passwords.
2. **Switch to `HttpOnly` Cookie Authentication over HTTPS (`CG-SEC-02`):** Replace `localStorage`/`sessionStorage` JWT storage with `HttpOnly`, `Secure`, `SameSite=Lax` cookies + CSRF protection behind TLS (`HSTS`).

### Short-Term Hardening (Medium)
3. **Add RBAC & Ownership Dependencies (`CG-SEC-03`):** Enforce `require_roles("SECURITY_ADMIN")` on configuration/scan/remediation/settings mutations and scope resources/findings by tenant/account when multi-tenancy is introduced.
4. **Externalize Revocation & Rate Limiting (`CG-SEC-04`):** Move `jti` denylist and sliding-window counters to Redis (or persistent SQLite/PostgreSQL table) for restart persistence and multi-worker consistency.
5. **Patch Backend Dependencies (`CG-SEC-05`):** Upgrade `fastapi`, `starlette`, and `PyJWT`, and run `pip-audit` regularly alongside `npm audit`.

### Defense-in-Depth Polish (Low)
6. **Add Production HTTP Defenses (`CG-SEC-06`):** Set `ENABLE_API_DOCS=false`, configure `TrustedHostMiddleware`, and enforce strict `Content-Security-Policy`.
7. **Upgrade Password Work Factor & Storage (`CG-SEC-07`):** Raise PBKDF2-HMAC-SHA256 iterations from `120,000` to `600,000` (or adopt Argon2id) and migrate off local unencrypted SQLite for production deployments.
