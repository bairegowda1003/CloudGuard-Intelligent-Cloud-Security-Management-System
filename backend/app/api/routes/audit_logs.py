import math
from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import AuditLog
from app.schemas.audit_log import AuditLogOut
from app.schemas.common import PaginatedResponse
from app.services.audit_service import (
    as_utc_datetime,
    redact_sensitive_text,
    resolve_audit_actor,
    safe_parse_and_sanitize_metadata,
)

router = APIRouter(
    prefix="/audit-logs",
    tags=["Audit Logs"],
    dependencies=[Depends(get_current_user)],
)


def _serialize_audit_log(log: AuditLog) -> AuditLogOut:
    meta = safe_parse_and_sanitize_metadata(log.metadata_json)
    is_auth = (
        log.entity_type == "AUTH_SESSION"
        or log.action.upper().startswith("AUTH_")
        or "UNAUTHORIZED" in log.action.upper()
    )
    user_name, user_email = resolve_audit_actor(
        log.user,
        meta,
        action=log.action,
        default_system="Unauthenticated Client" if is_auth else "System",
    )
    return AuditLogOut(
        id=log.id,
        user_id=log.user_id,
        user_name=user_name,
        user_email=user_email,
        action=log.action,
        entity_type=log.entity_type,
        entity_id=log.entity_id,
        description=redact_sensitive_text(log.description),
        metadata=meta,
        status=str(meta.get("status", "SUCCESS")).upper(),
        created_at=as_utc_datetime(log.created_at),
    )


@router.get("", response_model=PaginatedResponse[AuditLogOut])
def list_audit_logs(
    search: str | None = Query(default=None),
    action: str | None = Query(default=None),
    entity_type: str | None = Query(default=None),
    status: str | None = Query(default=None, description="Optional status filter: SUCCESS, FAILED, DENIED"),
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

    ordered = query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())

    normalized_status = status.strip().upper() if status and status != "ALL" else None
    if normalized_status:
        serialized_all = [_serialize_audit_log(log) for log in ordered.all()]
        filtered = [item for item in serialized_all if item.status == normalized_status]
        total = len(filtered)
        start = (page - 1) * page_size
        items = filtered[start : start + page_size]
    else:
        total = query.count()
        items_raw = ordered.offset((page - 1) * page_size).limit(page_size).all()
        items = [_serialize_audit_log(log) for log in items_raw]

    total_pages = max(1, math.ceil(total / page_size))
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
