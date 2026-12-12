import math
from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import RemediationAction, SecurityFinding
from app.schemas.common import PaginatedResponse
from app.schemas.remediation import RemediationActionOut
from app.services.dashboard_service import safe_json_loads

router = APIRouter(
    prefix="/remediations",
    tags=["Remediation Centre"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=PaginatedResponse[RemediationActionOut])
def list_remediations(
    search: str | None = Query(default=None),
    approval_status: str | None = Query(default=None),
    execution_status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[RemediationActionOut]:
    query = (
        db.query(RemediationAction)
        .join(RemediationAction.finding)
        .options(
            joinedload(RemediationAction.finding).joinedload(SecurityFinding.resource),
            joinedload(RemediationAction.approver),
        )
    )

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                RemediationAction.proposed_action.ilike(pattern),
                SecurityFinding.title.ilike(pattern),
                SecurityFinding.finding_code.ilike(pattern),
            )
        )
    if approval_status and approval_status != "ALL":
        query = query.filter(RemediationAction.approval_status == approval_status)
    if execution_status and execution_status != "ALL":
        query = query.filter(RemediationAction.execution_status == execution_status)

    total = query.count()
    items_raw = (
        query.order_by(RemediationAction.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [
        RemediationActionOut(
            id=r.id,
            finding_id=r.finding_id,
            finding_code=r.finding.finding_code if r.finding else "N/A",
            finding_title=r.finding.title if r.finding else "Unknown Finding",
            finding_severity=r.finding.severity if r.finding else "MEDIUM",
            resource_name=r.finding.resource.resource_name
            if r.finding and r.finding.resource
            else "Unknown Resource",
            resource_type=r.finding.resource.resource_type
            if r.finding and r.finding.resource
            else "UNKNOWN",
            proposed_action=r.proposed_action,
            action_details=safe_json_loads(r.action_details_json),
            approval_status=r.approval_status,
            approved_by_name=r.approver.full_name if r.approver else None,
            approved_at=r.approved_at,
            execution_status=r.execution_status,
            executed_at=r.executed_at,
            execution_result=r.execution_result,
            created_at=r.created_at,
            is_preview_only=True,
        )
        for r in items_raw
    ]

    total_pages = max(1, math.ceil(total / page_size))
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
