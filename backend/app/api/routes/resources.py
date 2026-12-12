import math
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.engine.normalizer import normalize_resource_configuration
from app.models import CloudResource, SecurityFinding
from app.schemas.common import PaginatedResponse
from app.schemas.resource import CloudResourceDetailOut, CloudResourceOut
from app.services.dashboard_service import safe_json_loads

router = APIRouter(
    prefix="/resources",
    tags=["Cloud Resources"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=PaginatedResponse[CloudResourceOut])
def list_resources(
    search: str | None = Query(default=None, description="Filter by name, identifier, or region"),
    resource_type: str | None = Query(default=None),
    security_status: str | None = Query(default=None),
    region: str | None = Query(default=None),
    environment: str | None = Query(default=None),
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
    items_raw = (
        query.order_by(CloudResource.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    open_counts = dict(
        db.query(SecurityFinding.resource_id, func.count(SecurityFinding.id))
        .filter(SecurityFinding.status.in_(("OPEN", "IN_PROGRESS")))
        .group_by(SecurityFinding.resource_id)
        .all()
    )

    items = [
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
            created_at=r.created_at,
            updated_at=r.updated_at,
            is_simulated=True,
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


@router.get("/{resource_id}", response_model=CloudResourceDetailOut)
def get_resource_detail(resource_id: int, db: Session = Depends(get_db)) -> CloudResourceDetailOut:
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

    open_count = sum(1 for f in resource.findings if f.status in ("OPEN", "IN_PROGRESS"))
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
            "status": f.status,
            "risk_score": f.risk_score,
            "detected_at": f.detected_at,
        }
        for f in sorted(resource.findings, key=lambda x: x.detected_at, reverse=True)
    ]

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
        created_at=resource.created_at,
        updated_at=resource.updated_at,
        is_simulated=True,
        configuration=safe_json_loads(resource.configuration_json),
        configuration_valid=normalized.is_valid,
        validation_errors=normalized.validation_errors,
        environment_notice="LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION",
        findings=findings_payload,
    )
