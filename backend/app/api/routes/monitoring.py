from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.schemas.monitoring import (
    MonitoringAlertsResponseOut,
    MonitoringEventsResponseOut,
    MonitoringOverviewOut,
)
from app.services.observability_service import (
    get_monitoring_overview,
    list_active_alerts,
    list_security_events,
)

router = APIRouter(
    prefix="/monitoring",
    tags=["Security Observability & Monitoring"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/overview", response_model=MonitoringOverviewOut)
def read_monitoring_overview(
    db: Session = Depends(get_db),
) -> MonitoringOverviewOut:
    """
    Return aggregated simulated security posture, risk index, alert summary,
    longitudinal scan/compliance trends, and system telemetry.
    """
    return MonitoringOverviewOut(**get_monitoring_overview(db))


@router.get("/events", response_model=MonitoringEventsResponseOut)
def read_monitoring_events(
    search: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    category: str | None = Query(default=None),
    source: str | None = Query(default=None),
    include_redetected: bool = Query(
        default=False,
        description="Include repeated RE_DETECTED finding events across historical scans",
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> MonitoringEventsResponseOut:
    """
    Return unified chronological security events combined from AuditLog,
    ScanFindingEvent, and ScanRun without duplicating database rows.
    """
    return MonitoringEventsResponseOut(
        **list_security_events(
            db,
            search=search,
            severity=severity,
            category=category,
            source=source,
            include_redetected=include_redetected,
            page=page,
            page_size=page_size,
        )
    )


@router.get("/alerts", response_model=MonitoringAlertsResponseOut)
def read_monitoring_alerts(
    severity: str | None = Query(default=None),
    category: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> MonitoringAlertsResponseOut:
    """
    Return active simulated security alerts derived from open P1/Critical findings,
    failed assessments, pending remediations, and simulated configuration changes.
    """
    return MonitoringAlertsResponseOut(
        **list_active_alerts(
            db,
            severity=severity,
            category=category,
        )
    )
