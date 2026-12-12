import math
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.engine.types import SUPPORTED_RESOURCE_TYPES
from app.models import ScanFindingEvent, ScanRun, SecurityFinding, User
from app.schemas.common import PaginatedResponse
from app.schemas.scan import (
    AssessmentRunResponse,
    AssessmentStartRequest,
    ScanFindingSummaryOut,
    ScanRunDetailOut,
    ScanRunOut,
)
from app.services.assessment_service import run_simulated_assessment
from app.services.dashboard_service import safe_json_loads

router = APIRouter(
    prefix="/scans",
    tags=["Scan History"],
    dependencies=[Depends(get_current_user)],
)


def _serialize_scan(s: ScanRun) -> ScanRunOut:
    return ScanRunOut(
        id=s.id,
        cloud_account_id=s.cloud_account_id,
        account_name=s.cloud_account.account_name
        if s.cloud_account
        else "Local Simulation",
        scan_name=s.scan_name,
        scan_type=s.scan_type,
        scan_source=s.scan_source,
        scan_status=s.scan_status,
        total_resources=s.total_resources,
        total_rules_evaluated=s.total_rules_evaluated,
        total_findings=s.total_findings,
        critical_findings=s.critical_findings,
        high_findings=s.high_findings,
        medium_findings=s.medium_findings,
        low_findings=s.low_findings,
        new_findings_count=s.new_findings_count,
        updated_findings_count=s.updated_findings_count,
        resolved_findings_count=s.resolved_findings_count,
        not_assessed_count=s.not_assessed_count,
        error_message=s.error_message,
        started_at=s.started_at,
        completed_at=s.completed_at,
        is_simulated=True,
        environment_notice="LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION",
    )


def _collect_scan_findings(db: Session, scan: ScanRun) -> list[ScanFindingSummaryOut]:
    events = (
        db.query(ScanFindingEvent)
        .options(
            joinedload(ScanFindingEvent.finding).joinedload(SecurityFinding.resource)
        )
        .filter(ScanFindingEvent.scan_run_id == scan.id)
        .all()
    )
    if events:
        payload = [
            ScanFindingSummaryOut(
                id=ev.finding.id,
                finding_code=ev.finding.finding_code,
                source=ev.finding.source,
                rule_id=ev.finding.rule_id,
                event_type=ev.event_type,
                title=ev.finding.title,
                resource_name=ev.finding.resource.resource_name
                if ev.finding.resource
                else "Unknown",
                resource_type=ev.finding.resource.resource_type
                if ev.finding.resource
                else "UNKNOWN",
                category=ev.finding.category,
                severity=ev.finding.severity,
                risk_score=ev.finding.risk_score,
                status=ev.finding.status,
                detected_at=ev.finding.detected_at,
                last_detected_at=ev.finding.last_detected_at,
                resolved_at=ev.finding.resolved_at,
            )
            for ev in events
            if ev.finding is not None
        ]
        payload.sort(key=lambda x: x.risk_score, reverse=True)
        return payload

    return [
        ScanFindingSummaryOut(
            id=f.id,
            finding_code=f.finding_code,
            source=f.source,
            rule_id=f.rule_id,
            event_type="SEEDED_SNAPSHOT",
            title=f.title,
            resource_name=f.resource.resource_name if f.resource else "Unknown",
            resource_type=f.resource.resource_type if f.resource else "UNKNOWN",
            category=f.category,
            severity=f.severity,
            risk_score=f.risk_score,
            status=f.status,
            detected_at=f.detected_at,
            last_detected_at=f.last_detected_at,
            resolved_at=f.resolved_at,
        )
        for f in sorted(scan.findings, key=lambda x: x.risk_score, reverse=True)
    ]


@router.post("/assessment", response_model=AssessmentRunResponse)
def execute_simulated_assessment(
    payload: AssessmentStartRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentRunResponse:
    """Trigger the simulated CloudGuard rule-based security assessment engine."""
    req_data = payload or AssessmentStartRequest()
    if (
        req_data.resource_type
        and req_data.resource_type != "ALL"
        and req_data.resource_type not in SUPPORTED_RESOURCE_TYPES
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported resource_type '{req_data.resource_type}'.",
        )

    try:
        scan_run = run_simulated_assessment(
            db,
            current_user=current_user,
            resource_type=req_data.resource_type,
            cloud_account_id=req_data.cloud_account_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Simulated assessment execution failed: {exc}",
        ) from exc

    scan_loaded = (
        db.query(ScanRun)
        .options(joinedload(ScanRun.cloud_account))
        .filter(ScanRun.id == scan_run.id)
        .first()
    )
    base = _serialize_scan(scan_loaded or scan_run)
    return AssessmentRunResponse(
        **base.model_dump(),
        summary=safe_json_loads((scan_loaded or scan_run).summary_json),
    )


@router.get("", response_model=PaginatedResponse[ScanRunOut])
def list_scans(
    search: str | None = Query(default=None),
    scan_status: str | None = Query(default=None),
    scan_type: str | None = Query(default=None),
    scan_source: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ScanRunOut]:
    query = db.query(ScanRun).options(joinedload(ScanRun.cloud_account))

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                ScanRun.scan_name.ilike(pattern),
                ScanRun.scan_type.ilike(pattern),
            )
        )
    if scan_status and scan_status != "ALL":
        query = query.filter(ScanRun.scan_status == scan_status)
    if scan_type and scan_type != "ALL":
        query = query.filter(ScanRun.scan_type.ilike(f"%{scan_type}%"))
    if scan_source and scan_source != "ALL":
        query = query.filter(ScanRun.scan_source == scan_source)

    total = query.count()
    items_raw = (
        query.order_by(ScanRun.started_at.desc(), ScanRun.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [_serialize_scan(s) for s in items_raw]
    total_pages = max(1, math.ceil(total / page_size))
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{scan_id}", response_model=ScanRunDetailOut)
def get_scan_detail(scan_id: int, db: Session = Depends(get_db)) -> ScanRunDetailOut:
    scan = (
        db.query(ScanRun)
        .options(
            joinedload(ScanRun.cloud_account),
            joinedload(ScanRun.findings).joinedload(SecurityFinding.resource),
        )
        .filter(ScanRun.id == scan_id)
        .first()
    )
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scan run {scan_id} not found.",
        )

    duration_seconds: int | None = None
    if scan.completed_at and scan.started_at:
        duration_seconds = max(
            0, int((scan.completed_at - scan.started_at).total_seconds())
        )

    base = _serialize_scan(scan)
    findings_payload = _collect_scan_findings(db, scan)

    return ScanRunDetailOut(
        **base.model_dump(),
        account_identifier=scan.cloud_account.account_identifier
        if scan.cloud_account
        else "sim-local-0001-sandbox",
        region=scan.cloud_account.region if scan.cloud_account else "us-east-1",
        environment_type=scan.cloud_account.environment_type
        if scan.cloud_account
        else "DEMONSTRATION",
        duration_seconds=duration_seconds,
        summary=safe_json_loads(scan.summary_json),
        findings=findings_payload,
    )


@router.get("/{scan_id}/findings", response_model=list[ScanFindingSummaryOut])
def get_scan_findings(
    scan_id: int, db: Session = Depends(get_db)
) -> list[ScanFindingSummaryOut]:
    scan = (
        db.query(ScanRun)
        .options(joinedload(ScanRun.findings).joinedload(SecurityFinding.resource))
        .filter(ScanRun.id == scan_id)
        .first()
    )
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scan run {scan_id} not found.",
        )
    return _collect_scan_findings(db, scan)
