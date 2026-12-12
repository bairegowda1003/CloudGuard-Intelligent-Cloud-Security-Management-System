# CloudGuard – Intelligent Cloud Security Management System

Enterprise-grade cloud security posture management (CSPM) SaaS workspace.

> **Current Scope: Phase 1 (Frontend Design + Database Foundation)**  
> All cloud resources, findings, scan snapshots, and remediation records in Phase 1 are **local simulation / demonstration data** stored in SQLite (`backend/cloudguard.db`). No live AWS credentials or scanning engines are active yet.

## Tech Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui-style Radix primitives, Lucide React, Motion, Recharts
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2, Uvicorn
- **Database:** SQLite (`cloudguard.db`) + Alembic migrations

## Local Setup & Startup

### 1. Start the Backend (FastAPI + SQLite)

```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe seed.py
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

API docs available at: `http://127.0.0.1:8000/api/docs`

### 2. Start the Frontend (React + Vite)

```powershell
cd frontend
npm run dev
```

Application URL: `http://localhost:5173`

### Demo Login Credentials (Local Simulation)

- **Email:** `admin@cloudguard.local`
- **Password:** `CloudGuard@Demo1`
