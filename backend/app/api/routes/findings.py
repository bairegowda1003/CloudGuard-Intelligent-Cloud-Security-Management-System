import math
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import CloudResource, SecurityFinding
from app.schemas.common import PaginatedResponse
from app.schemas.finding import SecurityFindingDetailOut, SecurityFindingOut
from app.services.dashboard_service import safe_json_loads
from app.services.remediation_guidance_service import build_finding_guidance
from app.services.risk_scoring_service import PRIORITY_LABELS

router = APIRouter(
    prefix="/findings",
    tags=["Security Findings"],
    dependencies=[Depends(get_current_user)],
)


def _extract_risk_fields(finding: SecurityFinding) -> tuple[str, dict, list[str]]:
    priority = finding.priority if finding.priority in PRIORITY_LABELS else "P3"
    risk_factors = safe_json_loads(finding.risk_factors_json)
    raw_reasons = risk_factors.get("reasons", []) if isinstance(risk_factors, dict) else []
    risk_reasons = [str(r) for r in raw_reasons] if isinstance(raw_reasons, list) else []
    return priority, risk_factors, risk_reasons


@router.get("", response_model=PaginatedResponse[SecurityFindingOut])
def list_findings(
    search: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    category: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    resource_type: str | None = Query(default=None),
    source: str | None = Query(default=None),
    rule_id: str | None = Query(default=None),
    sort_by: str = Query(default="priority"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[SecurityFindingOut]:
    query = (
        db.query(SecurityFinding)
        .join(SecurityFinding.resource)
        .options(joinedload(SecurityFinding.resource))
    )

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                SecurityFinding.finding_code.ilike(pattern),
                SecurityFinding.title.ilike(pattern),
                SecurityFinding.category.ilike(pattern),
                SecurityFinding.rule_id.ilike(pattern),
                CloudResource.resource_name.ilike(pattern),
            )
        )
    if severity and severity != "ALL":
        query = query.filter(SecurityFinding.severity == severity)
    if priority and priority != "ALL":
        query = query.filter(SecurityFinding.priority == priority)
    if category and category != "ALL":
        query = query.filter(SecurityFinding.category == category)
    if status_filter and status_filter != "ALL":
        query = query.filter(SecurityFinding.status == status_filter)
    if resource_type and resource_type != "ALL":
        query = query.filter(CloudResource.resource_type == resource_type)
    if source and source != "ALL":
        query = query.filter(SecurityFinding.source == source)
    if rule_id and rule_id != "ALL":
        query = query.filter(SecurityFinding.rule_id == rule_id)

    total = query.count()
    if sort_by == "risk_score":
        order_clauses = (
            SecurityFinding.risk_score.desc(),
            SecurityFinding.priority_rank.asc(),
            SecurityFinding.detected_at.desc(),
        )
    else:
        order_clauses = (
            SecurityFinding.priority_rank.asc(),
            SecurityFinding.risk_score.desc(),
            SecurityFinding.detected_at.desc(),
        )
    items_raw = (
        query.order_by(*order_clauses)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = []
    for f in items_raw:
        pri, risk_factors, risk_reasons = _extract_risk_fields(f)
        items.append(
            SecurityFindingOut(
                id=f.id,
                scan_run_id=f.scan_run_id,
                resource_id=f.resource_id,
                resource_name=f.resource.resource_name if f.resource else "Unknown",
                resource_type=f.resource.resource_type if f.resource else "UNKNOWN",
                resource_region=f.resource.region if f.resource else "us-east-1",
                finding_code=f.finding_code,
                source=f.source,
                rule_id=f.rule_id,
                title=f.title,
                category=f.category,
                severity=f.severity,
                priority=pri,
                priority_rank=f.priority_rank,
                priority_label=PRIORITY_LABELS[pri],
                risk_score=f.risk_score,
                risk_factors=risk_factors,
                risk_reasons=risk_reasons,
                status=f.status,
                recommendation=f.recommendation,
                detected_at=f.detected_at,
                last_detected_at=f.last_detected_at,
                resolved_at=f.resolved_at,
                is_simulated=True,
                environment_notice="LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION",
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


@router.get("/{finding_id}", response_model=SecurityFindingDetailOut)
def get_finding_detail(finding_id: int, db: Session = Depends(get_db)) -> SecurityFindingDetailOut:
    finding = (
        db.query(SecurityFinding)
        .options(
            joinedload(SecurityFinding.resource),
            joinedload(SecurityFinding.scan_run),
            joinedload(SecurityFinding.remediation_actions),
        )
        .filter(SecurityFinding.id == finding_id)
        .first()
    )
    if not finding:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Security finding {finding_id} not found.",
        )

    remediations_payload = [
        {
            "id": r.id,
            "proposed_action": r.proposed_action,
            "approval_status": r.approval_status,
            "execution_status": r.execution_status,
            "created_at": r.created_at,
        }
        for r in finding.remediation_actions
    ]

    pri, risk_factors, risk_reasons = _extract_risk_fields(finding)

    return SecurityFindingDetailOut(
        id=finding.id,
        scan_run_id=finding.scan_run_id,
        resource_id=finding.resource_id,
        resource_name=finding.resource.resource_name if finding.resource else "Unknown",
        resource_type=finding.resource.resource_type if finding.resource else "UNKNOWN",
        resource_region=finding.resource.region if finding.resource else "us-east-1",
        finding_code=finding.finding_code,
        source=finding.source,
        rule_id=finding.rule_id,
        title=finding.title,
        category=finding.category,
        severity=finding.severity,
        priority=pri,
        priority_rank=finding.priority_rank,
        priority_label=PRIORITY_LABELS[pri],
        risk_score=finding.risk_score,
        risk_factors=risk_factors,
        risk_reasons=risk_reasons,
        status=finding.status,
        recommendation=finding.recommendation,
        detected_at=finding.detected_at,
        last_detected_at=finding.last_detected_at,
        resolved_at=finding.resolved_at,
        is_simulated=True,
        environment_notice="LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION",
        description=finding.description,
        evidence=safe_json_loads(finding.evidence_json),
        scan_name=finding.scan_run.scan_name if finding.scan_run else "Seeded Scan",
        remediation_actions=remediations_payload,
        guidance=build_finding_guidance(finding),
    )
