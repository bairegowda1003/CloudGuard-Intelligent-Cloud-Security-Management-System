import math
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import ScanRun, SecurityFinding
from app.schemas.common import PaginatedResponse
from app.schemas.scan import ScanFindingSummaryOut, ScanRunDetailOut, ScanRunOut

router = APIRouter(
    prefix="/scans",
    tags=["Scan History"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=PaginatedResponse[ScanRunOut])
def list_scans(
    search: str | None = Query(default=None),
    scan_status: str | None = Query(default=None),
    scan_type: str | None = Query(default=None),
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

    total = query.count()
    items_raw = (
        query.order_by(ScanRun.started_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [
        ScanRunOut(
            id=s.id,
            cloud_account_id=s.cloud_account_id,
            account_name=s.cloud_account.account_name if s.cloud_account else "Local Simulation",
            scan_name=s.scan_name,
            scan_type=s.scan_type,
            scan_status=s.scan_status,
            total_resources=s.total_resources,
            total_findings=s.total_findings,
            critical_findings=s.critical_findings,
            high_findings=s.high_findings,
            medium_findings=s.medium_findings,
            low_findings=s.low_findings,
            started_at=s.started_at,
            completed_at=s.completed_at,
            is_simulated=True,
        )
        for s in items_raw
    ]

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

    findings_payload = [
        ScanFindingSummaryOut(
            id=f.id,
            finding_code=f.finding_code,
            title=f.title,
            resource_name=f.resource.resource_name if f.resource else "Unknown",
            category=f.category,
            severity=f.severity,
            risk_score=f.risk_score,
            status=f.status,
            detected_at=f.detected_at,
        )
        for f in sorted(scan.findings, key=lambda x: x.risk_score, reverse=True)
    ]

    return ScanRunDetailOut(
        id=scan.id,
        cloud_account_id=scan.cloud_account_id,
        account_name=scan.cloud_account.account_name
        if scan.cloud_account
        else "Local Simulation",
        account_identifier=scan.cloud_account.account_identifier
        if scan.cloud_account
        else "sim-local-0001-sandbox",
        region=scan.cloud_account.region if scan.cloud_account else "us-east-1",
        environment_type=scan.cloud_account.environment_type
        if scan.cloud_account
        else "DEMONSTRATION",
        scan_name=scan.scan_name,
        scan_type=scan.scan_type,
        scan_status=scan.scan_status,
        total_resources=scan.total_resources,
        total_findings=scan.total_findings,
        critical_findings=scan.critical_findings,
        high_findings=scan.high_findings,
        medium_findings=scan.medium_findings,
        low_findings=scan.low_findings,
        started_at=scan.started_at,
        completed_at=scan.completed_at,
        duration_seconds=duration_seconds,
        findings=findings_payload,
        is_simulated=True,
    )
