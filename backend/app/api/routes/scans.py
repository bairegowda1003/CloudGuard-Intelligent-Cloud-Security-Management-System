import math
from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import ScanRun
from app.schemas.common import PaginatedResponse
from app.schemas.scan import ScanRunOut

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
        query = query.filter(ScanRun.scan_type == scan_type)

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
