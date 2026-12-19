# CloudGuard – System Architecture (Phase 1)

## 1. Architectural Overview

CloudGuard is structured as a decoupled full-stack web application designed to run locally without external cloud dependencies in Phase 1 while providing clean extension boundaries for Phase 2 AWS assessment and remediation modules.

```
React + TypeScript (Vite, port 5173)
        │  /api/* (Vite Dev Proxy / CORS)
        ▼
FastAPI REST Layer (Python, port 8000)
        │
        ├── API Routers (app/api/routes/*)
        ├── Pydantic Schemas (app/schemas/*)
        ├── Service Layer (app/services/*)
        └── SQLAlchemy ORM (app/models/*)
                │
                ▼
        SQLite Database (backend/cloudguard.db)
        Managed via Alembic Migrations (backend/migrations/*)
```

## 2. Phase 1 vs. Phase 2 Separation

### Implemented in Phase 1
- **Presentation Layer**: Dark cybersecurity SaaS UI (`#07111F` canvas, `#0D1B2A` cards, `#22D3EE` cyan & `#14B8A6` teal accents), collapsible sidebar navigation, 3D CSS/SVG animated shield emblem, and 9 navigable views.
- **API Foundation**: FastAPI service exposing read-only demonstration endpoints plus local demo login verification.
- **Database Foundation**: Normalized 8-table SQLite schema (`cloudguard.db`) managed by Alembic with foreign keys, check constraints, and indexes.
- **Deterministic Seed Data**: Idempotent seeding of 1 demo user, 1 local simulation account, 14 simulated cloud resources, 4 historical scan runs, 12 security findings, 5 remediation preview items, 7 audit logs, and 8 application settings.

### Reserved for Phase 2
- AWS STS / IAM role onboarding (read-only assessment).
- Boto3 collectors & rule engine for S3 Buckets, IAM Users/Policies, and EC2 Security Groups.
- Live scan execution triggered from the Scan History page.
- Administrator-approved remediation execution engine.
- Downloadable PDF/CSV compliance report generator.
- Production authentication & RBAC enforcement.

## 3. Database Entity Relationships

- `cloud_accounts` (1) ──< (N) `cloud_resources`
- `cloud_accounts` (1) ──< (N) `scan_runs`
- `scan_runs` (1) ──< (N) `security_findings`
- `cloud_resources` (1) ──< (N) `security_findings`
- `security_findings` (1) ──< (N) `remediation_actions`
- `users` (1) ──< (N) `remediation_actions` (`approved_by`)
- `users` (1) ──< (N) `audit_logs`
- `application_settings` stores key/value platform configuration flags.
