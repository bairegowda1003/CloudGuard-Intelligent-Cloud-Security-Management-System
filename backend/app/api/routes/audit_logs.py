import math
from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import AuditLog
from app.schemas.audit_log import AuditLogOut
from app.schemas.common import PaginatedResponse
from app.services.dashboard_service import safe_json_loads

router = APIRouter(
    prefix="/audit-logs",
    tags=["Audit Logs"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=PaginatedResponse[AuditLogOut])
def list_audit_logs(
    search: str | None = Query(default=None),
    action: str | None = Query(default=None),
    entity_type: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AuditLogOut]:
    query = db.query(AuditLog).options(joinedload(AuditLog.user))

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                AuditLog.action.ilike(pattern),
                AuditLog.description.ilike(pattern),
                AuditLog.entity_id.ilike(pattern),
                AuditLog.entity_type.ilike(pattern),
            )
        )
    if action and action != "ALL":
        query = query.filter(AuditLog.action == action)
    if entity_type and entity_type != "ALL":
        query = query.filter(AuditLog.entity_type == entity_type)

    total = query.count()
    items_raw = (
        query.order_by(AuditLog.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = []
    for log in items_raw:
        meta = safe_json_loads(log.metadata_json)
        items.append(
            AuditLogOut(
                id=log.id,
                user_id=log.user_id,
                user_name=log.user.full_name if log.user else "System",
                user_email=log.user.email if log.user else None,
                action=log.action,
                entity_type=log.entity_type,
                entity_id=log.entity_id,
                description=log.description,
                metadata=meta,
                status=str(meta.get("status", "SUCCESS")),
                created_at=log.created_at,
            )
        )

    total_pages = max(1, math.ceil(total / page_size))
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
