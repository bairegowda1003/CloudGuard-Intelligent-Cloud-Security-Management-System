from fastapi import APIRouter

from app.api.routes import (
    assessment,
    audit_logs,
    auth,
    compliance,
    dashboard,
    findings,
    health,
    monitoring,
    remediations,
    reports,
    resources,
    scans,
    settings,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(assessment.router)
api_router.include_router(compliance.router)
api_router.include_router(dashboard.router)
api_router.include_router(resources.router)
api_router.include_router(findings.router)
api_router.include_router(monitoring.router)
api_router.include_router(scans.router)
api_router.include_router(remediations.router)
api_router.include_router(reports.router)
api_router.include_router(audit_logs.router)
api_router.include_router(settings.router)
