from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.schemas.compliance import (
    ComplianceFrameworkDetailOut,
    ComplianceOverviewOut,
)
from app.services.compliance_service import (
    get_compliance_overview,
    get_framework_detail,
)

router = APIRouter(
    prefix="/compliance",
    tags=["Compliance Assessment"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/overview", response_model=ComplianceOverviewOut)
def read_compliance_overview(
    scan_id: int | None = Query(default=None, description="Optional assessment ScanRun ID"),
    db: Session = Depends(get_db),
) -> ComplianceOverviewOut:
    """Return simulated partial compliance posture across CIS AWS, AWS FSBP, and NIST CSF."""
    try:
        payload = get_compliance_overview(db, scan_id=scan_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return ComplianceOverviewOut(**payload)


@router.get("/frameworks/{framework_code}", response_model=ComplianceFrameworkDetailOut)
def read_compliance_framework_detail(
    framework_code: str,
    scan_id: int | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    resource_type: str | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> ComplianceFrameworkDetailOut:
    """Return control-level and resource-level simulated compliance evaluations for one framework."""
    try:
        payload = get_framework_detail(
            db,
            framework_code,
            scan_id=scan_id,
            status_filter=status_filter,
            resource_type=resource_type,
            search=search,
        )
    except KeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return ComplianceFrameworkDetailOut(**payload)
