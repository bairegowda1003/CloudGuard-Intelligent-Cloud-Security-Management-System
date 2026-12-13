from datetime import datetime, timezone
import json
import math
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import ValidationError
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.engine.normalizer import normalize_resource_configuration
from app.models import AuditLog, CloudResource, SecurityFinding, User
from app.schemas.common import PaginatedResponse
from app.schemas.monitoring import ResourceTimelineResponseOut
from app.schemas.resource import (
    CloudResourceDetailOut,
    CloudResourceOut,
    S3BucketConfigUpdate,
    SimulatedResourceConfigUpdateRequest,
)
from app.services.dashboard_service import safe_json_loads
from app.services.observability_service import get_resource_timeline

router = APIRouter(
    prefix="/resources",
    tags=["Cloud Resources"],
    dependencies=[Depends(get_current_user)],
)


def _extract_resource_risk(resource: CloudResource) -> tuple[float, str, str | None, list[str]]:
    rf = safe_json_loads(resource.risk_factors_json)
    grade = str(rf.get("risk_grade", "LOW")) if isinstance(rf, dict) else "LOW"
    highest_pri = rf.get("highest_priority") if isinstance(rf, dict) else None
    raw_reasons = rf.get("reasons", []) if isinstance(rf, dict) else []
    reasons = [str(item) for item in raw_reasons] if isinstance(raw_reasons, list) else []
    return round(float(resource.risk_score or 0.0), 1), grade, highest_pri, reasons


@router.get("", response_model=PaginatedResponse[CloudResourceOut])
def list_resources(
    search: str | None = Query(default=None, description="Filter by name, identifier, or region"),
    resource_type: str | None = Query(default=None),
    security_status: str | None = Query(default=None),
    region: str | None = Query(default=None),
    environment: str | None = Query(default=None),
    sort_by: str = Query(default="risk_score"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CloudResourceOut]:
    query = db.query(CloudResource).options(joinedload(CloudResource.cloud_account))

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                CloudResource.resource_name.ilike(pattern),
                CloudResource.resource_identifier.ilike(pattern),
                CloudResource.region.ilike(pattern),
            )
        )
    if resource_type and resource_type != "ALL":
        query = query.filter(CloudResource.resource_type == resource_type)
    if security_status and security_status != "ALL":
        query = query.filter(CloudResource.security_status == security_status)
    if region and region != "ALL":
        query = query.filter(CloudResource.region == region)
    if environment and environment != "ALL":
        query = query.filter(CloudResource.environment == environment)

    total = query.count()
    order_clause = (
        (CloudResource.risk_score.desc(), CloudResource.id.asc())
        if sort_by == "risk_score"
        else (CloudResource.id.asc(),)
    )
    items_raw = (
        query.order_by(*order_clause)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    from app.services.risk_scoring_service import get_authoritative_finding_source

    auth_source = get_authoritative_finding_source(db)
    open_counts = dict(
        db.query(SecurityFinding.resource_id, func.count(SecurityFinding.id))
        .filter(
            SecurityFinding.source == auth_source,
            SecurityFinding.status.in_(("OPEN", "IN_PROGRESS")),
        )
        .group_by(SecurityFinding.resource_id)
        .all()
    )

    items = []
    for r in items_raw:
        r_score, r_grade, r_pri, r_reasons = _extract_resource_risk(r)
        items.append(
            CloudResourceOut(
                id=r.id,
                cloud_account_id=r.cloud_account_id,
                account_name=r.cloud_account.account_name if r.cloud_account else "Local Simulation",
                provider=r.cloud_account.provider if r.cloud_account else "LOCAL_SIMULATION",
                resource_name=r.resource_name,
                resource_type=r.resource_type,
                resource_identifier=r.resource_identifier,
                region=r.region,
                environment=r.environment,
                security_status=r.security_status,
                open_findings_count=open_counts.get(r.id, 0),
                risk_score=r_score,
                risk_grade=r_grade,
                highest_priority=r_pri,
                risk_reasons=r_reasons,
                created_at=r.created_at,
                updated_at=r.updated_at,
                is_simulated=True,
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


def _serialize_resource_detail(resource: CloudResource, db: Session) -> CloudResourceDetailOut:
    from app.services.risk_scoring_service import get_authoritative_finding_source

    auth_source = get_authoritative_finding_source(db)
    open_count = sum(
        1
        for f in resource.findings
        if f.source == auth_source and f.status in ("OPEN", "IN_PROGRESS")
    )
    normalized = normalize_resource_configuration(
        resource_id=resource.id,
        resource_name=resource.resource_name,
        resource_type=resource.resource_type,
        resource_identifier=resource.resource_identifier,
        region=resource.region,
        environment=resource.environment,
        configuration_json=resource.configuration_json,
    )
    findings_payload = [
        {
            "id": f.id,
            "finding_code": f.finding_code,
            "source": f.source,
            "rule_id": f.rule_id,
            "title": f.title,
            "severity": f.severity,
            "priority": f.priority,
            "status": f.status,
            "risk_score": f.risk_score,
            "detected_at": f.detected_at,
        }
        for f in sorted(
            resource.findings,
            key=lambda x: (x.priority_rank, -x.risk_score),
        )
    ]

    r_score, r_grade, r_pri, r_reasons = _extract_resource_risk(resource)

    return CloudResourceDetailOut(
        id=resource.id,
        cloud_account_id=resource.cloud_account_id,
        account_name=resource.cloud_account.account_name
        if resource.cloud_account
        else "Local Simulation",
        provider=resource.cloud_account.provider
        if resource.cloud_account
        else "LOCAL_SIMULATION",
        resource_name=resource.resource_name,
        resource_type=resource.resource_type,
        resource_identifier=resource.resource_identifier,
        region=resource.region,
        environment=resource.environment,
        security_status=resource.security_status,
        open_findings_count=open_count,
        risk_score=r_score,
        risk_grade=r_grade,
        highest_priority=r_pri,
        risk_reasons=r_reasons,
        created_at=resource.created_at,
        updated_at=resource.updated_at,
        is_simulated=bool(
            resource.cloud_account
            and resource.cloud_account.provider == "LOCAL_SIMULATION"
        ),
        configuration=safe_json_loads(resource.configuration_json),
        configuration_valid=normalized.is_valid,
        validation_errors=normalized.validation_errors,
        environment_notice="LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION",
        findings=findings_payload,
    )


def _load_resource_or_404(db: Session, resource_id: int) -> CloudResource:
    resource = (
        db.query(CloudResource)
        .options(
            joinedload(CloudResource.cloud_account),
            joinedload(CloudResource.findings),
        )
        .filter(CloudResource.id == resource_id)
        .first()
    )
    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulated cloud resource {resource_id} not found.",
        )
    return resource


@router.get("/{resource_id}", response_model=CloudResourceDetailOut)
def get_resource_detail(resource_id: int, db: Session = Depends(get_db)) -> CloudResourceDetailOut:
    resource = _load_resource_or_404(db, resource_id)
    return _serialize_resource_detail(resource, db)


@router.get("/{resource_id}/timeline", response_model=ResourceTimelineResponseOut)
def read_resource_timeline(
    resource_id: int,
    include_redetected: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> ResourceTimelineResponseOut:
    """Return chronological observability events for a single simulated resource."""
    try:
        return ResourceTimelineResponseOut(
            **get_resource_timeline(
                db,
                resource_id,
                include_redetected=include_redetected,
            )
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post("/{resource_id}/configuration", response_model=CloudResourceDetailOut)
def update_simulated_resource_configuration(
    resource_id: int,
    payload: SimulatedResourceConfigUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CloudResourceDetailOut:
    """
    Update configuration_json for a supported locally simulated cloud resource (S3_BUCKET).
    Does not resolve findings automatically; re-assessment must be run to update finding state.
    """
    resource = _load_resource_or_404(db, resource_id)
    previous_config = safe_json_loads(resource.configuration_json)

    is_local_account = bool(
        resource.cloud_account and resource.cloud_account.provider == "LOCAL_SIMULATION"
    )
    is_simulated_flag = previous_config.get("simulated") is True
    if not is_local_account or not is_simulated_flag:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only resources marked as simulated in a LOCAL_SIMULATION account can be edited.",
        )

    if resource.resource_type != "S3_BUCKET":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Configuration editing is not supported for resource type '{resource.resource_type}'.",
        )

    try:
        validated_s3 = S3BucketConfigUpdate.model_validate(payload.configuration)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.errors()[0].get("msg", "Invalid S3 bucket configuration."),
        ) from exc

    updated_config = validated_s3.model_dump()
    now = datetime.now(timezone.utc)

    resource.configuration_json = json.dumps(updated_config)
    resource.updated_at = now

    db.add(
        AuditLog(
            user_id=current_user.id,
            action="SIMULATED_RESOURCE_CONFIGURATION_UPDATED",
            entity_type="CLOUD_RESOURCE",
            entity_id=f"{resource.resource_name} (#{resource.id})",
            description=(
                f"Updated simulated {resource.resource_type} configuration for "
                f"'{resource.resource_name}' (resource ID {resource.id})."
            ),
            metadata_json=json.dumps(
                {
                    "status": "SUCCESS",
                    "simulated": True,
                    "resource_id": resource.id,
                    "resource_name": resource.resource_name,
                    "resource_type": resource.resource_type,
                    "previous_configuration": previous_config,
                    "updated_configuration": updated_config,
                }
            ),
            created_at=now,
        )
    )
    db.commit()
    resource = _load_resource_or_404(db, resource_id)
    return _serialize_resource_detail(resource, db)
