# CloudGuard – Complete Installation & Startup Guide

This guide walks you step-by-step through setting up and running **CloudGuard** (`LOCAL_SIMULATION` mode) on **Windows PowerShell** using **two dedicated terminals**—one for the FastAPI backend and one for the React + Vite frontend.

> [!IMPORTANT]
> CloudGuard runs strictly locally using SQLite (`backend/cloudguard.db`). No AWS, Azure, or GCP account or cloud credentials are required.

---

## 1. Prerequisites

Ensure the following tools are installed on your machine:

- **Python 3.12+** (verified on Python `3.12.4`)
- **Node.js (v18+) & npm** (verified on Node `v22.13.0`, npm `10.9.2`)
- **Git** (verified on `git version 2.54.0.windows.1`)
- **VS Code** (or another code editor) and **Windows PowerShell**

Verify each installation before proceeding:

```powershell
python --version   # Checks that Python 3.12+ is installed and accessible on PATH
node --version     # Checks that the Node.js JavaScript runtime is installed
npm --version      # Checks that the npm package manager is available
git --version      # Checks that Git CLI is installed for cloning the repository
```

If you have not cloned the repository yet:

```powershell
git clone https://github.com/bairegowda1003/CloudGuard-Intelligent-Cloud-Security-Management-System.git
cd CloudGuard-Intelligent-Cloud-Security-Management-System
```

---

## 2. Backend Setup (Terminal 1 – FastAPI + SQLite)

Run all backend commands in a **dedicated PowerShell terminal (Terminal 1)** and keep it open while using CloudGuard.

```powershell
# 1. Navigate into the backend directory
cd "C:\Users\BAIRE GOWDA\Downloads\CLOUDGUARD\backend"

# 2. Create a Python virtual environment if it does not already exist
if (!(Test-Path .venv)) { python -m venv .venv }

# 3. Activate the virtual environment for this PowerShell session
.\.venv\Scripts\Activate.ps1

# 4. Install Python dependencies from backend/requirements.txt
python -m pip install -r requirements.txt

# 5. Apply Alembic database migrations to backend/cloudguard.db
alembic upgrade head

# 6. INITIAL SETUP ONLY: Seed sample simulation data on a fresh/empty database
#    Skip this command if backend/cloudguard.db already contains your working data.
python seed.py

# 7. Start the FastAPI backend server (keep this terminal running)
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### What Each Backend Step Does
- **`python -m venv .venv`**: Creates an isolated Python environment inside `backend/.venv` (skipped safely if `.venv` already exists).
- **`.\.venv\Scripts\Activate.ps1`**: Activates the virtual environment so `python`, `alembic`, and `uvicorn` use `.venv` dependencies rather than global Python packages.
- **`python -m pip install -r requirements.txt`**: Installs FastAPI (`0.115.6`), Uvicorn (`0.34.0`), SQLAlchemy (`2.0.36`), Pydantic (`2.10.4`), Pydantic Settings (`2.7.1`), Alembic (`1.14.0`), and PyJWT (`2.10.1`).
- **`alembic upgrade head`**: Applies schema migrations (`backend/migrations/`) safely to `backend/cloudguard.db` without deleting existing records.
- **`python seed.py`**: Populates baseline demonstration data (1 demo admin user, 1 simulated sandbox account, 14 simulated resources, historical scans/findings, and default settings) using existence checks. **Run only on initial setup**; skip if you already have assessed or modified records you wish to preserve.
- **`uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`**: Starts the backend API server and prints `Application startup complete`.

### Backend URLs
- **Backend API Base:** `http://127.0.0.1:8000`
- **Health Check:** `http://127.0.0.1:8000/api/health`
- **Swagger UI (`ENABLE_API_DOCS=true`):** `http://127.0.0.1:8000/api/docs`

---

## 3. Environment Configuration (Optional `.env`)

CloudGuard works **out of the box without a `.env` file** during local development because `backend/app/core/config.py` automatically generates an ephemeral 48-byte CSPRNG `JWT_SECRET_KEY` per server start.

If you want tokens to stay valid across backend restarts, create `backend/.env` from `backend/.env.example`:

```powershell
# Run inside backend/
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

> [!CAUTION]
> If you create `backend/.env`, **you must replace** `JWT_SECRET_KEY=replace-with-a-cryptographically-random-secret-key` with the generated 48-byte random value (minimum 32 characters). `backend/app/core/config.py` intentionally rejects `replace-with-*` placeholders on startup. Never commit `.env` to Git (`.gitignore` excludes `.env` and `.env.*`).

| Variable | Verified Default | Description |
| :--- | :--- | :--- |
| `JWT_SECRET_KEY` | Ephemeral CSPRNG fallback (`48` bytes) | HMAC signing key (>= 32 chars, no `replace-with-*` prefix) |
| `JWT_ALGORITHM` | `"HS256"` | Allowed algorithms: `HS256`, `HS384`, `HS512` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | JWT expiration time in minutes (`1–1440`) |
| `AUTH_RATE_LIMIT_MAX_ATTEMPTS` | `5` | Max failed login attempts per rate-limit window |
| `AUTH_RATE_LIMIT_WINDOW_SECONDS` | `60` | Sliding-window duration in seconds (`429` throttle) |
| `AUTH_MAX_REQUEST_BODY_BYTES` | `16384` | Maximum request payload size (`16 KB`) on `/api/auth/*` (`413`) |
| `ENABLE_API_DOCS` | `True` | Serves `/api/docs` & `/api/openapi.json` when `True`; disables (`404`) when `False` |
| `CORS_ORIGINS` | `["http://127.0.0.1:5180", "http://localhost:5180"]` | Allowed frontend origins |

---

## 4. Frontend Setup (Terminal 2 – React + Vite)

Open a **second PowerShell terminal (Terminal 2)** while leaving Terminal 1 running.

```powershell
# 1. Navigate into the frontend directory
cd "C:\Users\BAIRE GOWDA\Downloads\CLOUDGUARD\frontend"

# 2. Install Node.js dependencies from frontend/package.json
npm install

# 3. Start the Vite development server (keep this terminal running)
npm run dev
```

- **`npm install`**: Installs React 18, TypeScript, Tailwind CSS, Recharts, Three.js, React Three Fiber, and Vite into `frontend/node_modules`.
- **`npm run dev`**: Runs Vite configured via `frontend/vite.config.ts` on **`http://127.0.0.1:5180`** (`strictPort: true`) and automatically proxies `/api/*` requests to **`http://127.0.0.1:8000`**.

---

## 5. Running the Complete Application & Demo Access

| Terminal | Directory | Command | Purpose |
| :--- | :--- | :--- | :--- |
| **Terminal 1 (Backend)** | `backend/` | `uvicorn app.main:app --reload --host 127.0.0.1 --port 8000` | Starts FastAPI API & SQLite |
| **Terminal 2 (Frontend)** | `frontend/` | `npm run dev` | Starts React app on port `5180` |

### Recommended Startup Order
1. Start **Terminal 1 (Backend)** first and wait until FastAPI reports `Application startup complete`.
2. Open **Terminal 2 (Frontend)** and run `npm run dev`.
3. Open **`http://127.0.0.1:5180`** in your browser.
4. Click **Sign in** / **Enter Console** to navigate to `/login`, then click **Sign in** (pre-filled with the local non-production demo account `admin@cloudguard.local`, role `SECURITY_ADMIN`, created by `backend/seed.py`).
5. **Stopping the servers:** Press **`Ctrl + C`** inside each PowerShell terminal when finished.

---

## 6. Verification Commands

Run automated backend tests and frontend type/build checks anytime:

```powershell
# Backend test suite (57 tests against isolated in-memory SQLite DBs)
cd "C:\Users\BAIRE GOWDA\Downloads\CLOUDGUARD\backend"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Frontend TypeScript check & production build
cd "C:\Users\BAIRE GOWDA\Downloads\CLOUDGUARD\frontend"
npm run typecheck
npm run build
```

---

## 7. Troubleshooting

| Issue | Solution |
| :--- | :--- |
| **`python` is not recognized** | Install Python 3.12+ with **Add Python to PATH** enabled (or test `py -3.12`), then reopen PowerShell. |
| **`node` or `npm` is not recognized** | Install Node.js LTS (`v18+`) and restart PowerShell so system `PATH` updates. |
| **`Activate.ps1` execution policy blocked** | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once in PowerShell, then retry `.\.venv\Scripts\Activate.ps1`. |
| **Port `8000` already in use** | Inspect and stop the existing process: `Get-NetTCPConnection -LocalPort 8000 \| Select-Object OwningProcess`. |
| **Port `5180` already in use** | `vite.config.ts` sets `strictPort: true`; identify and close the conflicting process on `5180` via `Get-NetTCPConnection -LocalPort 5180`. |
| **Backend unavailable / API proxy errors** | Verify Terminal 1 is still running without errors and open `http://127.0.0.1:8000/api/health` directly. |
| **Missing Python modules (`ModuleNotFoundError`)** | Verify `(.venv)` is active in Terminal 1, then run `python -m pip install -r requirements.txt`. |
| **Missing frontend dependencies** | Inside `frontend/`, run `npm install` again and restart `npm run dev`. |
| **Database migration or `.env` startup error** | Confirm your terminal is inside `backend/` (where `alembic.ini` resides), run `alembic upgrade head`, and check that `JWT_SECRET_KEY` in `backend/.env` is not `replace-with-*`. Do not delete `cloudguard.db`. |
