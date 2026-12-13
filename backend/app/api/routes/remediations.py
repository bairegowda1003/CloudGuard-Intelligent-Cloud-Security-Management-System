from datetime import datetime, timezone
import json
import math
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import AuditLog, RemediationAction, SecurityFinding, User
from app.schemas.common import PaginatedResponse
from app.schemas.remediation import (
    RemediationActionOut,
    RemediationApplySimulationRequest,
    RemediationDecisionRequest,
    RemediationProposeRequest,
)
from app.services.dashboard_service import safe_json_loads
from app.services.remediation_guidance_service import (
    build_finding_guidance,
    propose_remediation_for_finding,
)

router = APIRouter(
    prefix="/remediations",
    tags=["Remediation Centre"],
    dependencies=[Depends(get_current_user)],
)


def _serialize_remediation(r: RemediationAction) -> RemediationActionOut:
    finding = r.finding
    return RemediationActionOut(
        id=r.id,
        finding_id=r.finding_id,
        finding_code=finding.finding_code if finding else "N/A",
        finding_title=finding.title if finding else "Unknown Finding",
        finding_severity=finding.severity if finding else "MEDIUM",
        finding_source=finding.source if finding else "SEEDED",
        rule_id=finding.rule_id if finding else None,
        finding_priority=finding.priority if finding else "P3",
        finding_risk_score=finding.risk_score if finding else 0.0,
        finding_status=finding.status if finding else "OPEN",
        resource_name=finding.resource.resource_name
        if finding and finding.resource
        else "Unknown Resource",
        resource_type=finding.resource.resource_type
        if finding and finding.resource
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
        guidance=build_finding_guidance(finding) if finding else None,
    )


def _load_remediation_or_404(db: Session, remediation_id: int) -> RemediationAction:
    remediation = (
        db.query(RemediationAction)
        .options(
            joinedload(RemediationAction.finding).joinedload(SecurityFinding.resource),
            joinedload(RemediationAction.approver),
        )
        .filter(RemediationAction.id == remediation_id)
        .first()
    )
    if not remediation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Remediation action {remediation_id} not found.",
        )
    return remediation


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

    items = [_serialize_remediation(r) for r in items_raw]
    total_pages = max(1, math.ceil(total / page_size))
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("/propose", response_model=RemediationActionOut)
def propose_remediation(
    payload: RemediationProposeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RemediationActionOut:
    """
    Create a PENDING simulated remediation proposal for an existing security finding
    using the central guidance service. Prevents duplicate pending proposals (409)
    and never alters live or simulated resource configuration.
    """
    remediation = propose_remediation_for_finding(
        db,
        finding_id=payload.finding_id,
        current_user=current_user,
        note=payload.note,
    )
    return _serialize_remediation(remediation)


@router.post("/{remediation_id}/decision", response_model=RemediationActionOut)
def decide_remediation(
    remediation_id: int,
    payload: RemediationDecisionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RemediationActionOut:
    """Approve or reject a pending simulated remediation action and record an audit log."""
    remediation = _load_remediation_or_404(db, remediation_id)
    if remediation.approval_status != "PENDING":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Remediation REM-{remediation.id:03d} is already {remediation.approval_status}.",
        )
    if (
        payload.decision == "APPROVED"
        and remediation.finding
        and remediation.finding.status in ("RESOLVED", "ACCEPTED_RISK")
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Cannot approve REM-{remediation.id:03d}: linked finding "
                f"{remediation.finding.finding_code} is already {remediation.finding.status.replace('_', ' ')}."
            ),
        )

    now = datetime.now(timezone.utc)
    note = (payload.comment or "").strip()
    finding_code = remediation.finding.finding_code if remediation.finding else "N/A"
    resource_name = (
        remediation.finding.resource.resource_name
        if remediation.finding and remediation.finding.resource
        else "Unknown Resource"
    )

    remediation.approval_status = payload.decision
    remediation.approved_by = current_user.id
    remediation.approved_at = now
    if payload.decision == "APPROVED":
        base_note = (
            "Approved in SQLite local simulation queue; ready for simulated apply (no live AWS resource modified)."
        )
    else:
        base_note = "Rejected in SQLite local simulation queue; no simulated or cloud changes applied."
    remediation.execution_result = f"{base_note} Note: {note}" if note else base_note

    audit_action = (
        "REMEDIATION_APPROVED_SIMULATED"
        if payload.decision == "APPROVED"
        else "REMEDIATION_REJECTED_SIMULATED"
    )
    db.add(
        AuditLog(
            user_id=current_user.id,
            action=audit_action,
            entity_type="REMEDIATION_ACTION",
            entity_id=f"REM-{remediation.id:03d}",
            description=(
                f"{'Approved' if payload.decision == 'APPROVED' else 'Rejected'} simulated "
                f"remediation for {finding_code} on {resource_name}."
            ),
            metadata_json=json.dumps(
                {
                    "status": payload.decision,
                    "simulated": True,
                    "live_cloud_modified": False,
                    "finding_code": finding_code,
                    "comment": note or None,
                }
            ),
            created_at=now,
        )
    )
    db.commit()
    remediation = _load_remediation_or_404(db, remediation_id)
    return _serialize_remediation(remediation)


@router.post("/{remediation_id}/apply-simulation", response_model=RemediationActionOut)
def apply_remediation_simulation(
    remediation_id: int,
    payload: RemediationApplySimulationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RemediationActionOut:
    """
    Record simulated remediation execution in SQLite for an APPROVED action.
    Does not contact or modify any real AWS, Azure, or GCP infrastructure.
    """
    if not payload.confirm_simulation:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit administrator confirmation is required to apply simulated remediation.",
        )

    remediation = _load_remediation_or_404(db, remediation_id)
    if remediation.finding and remediation.finding.status in ("RESOLVED", "ACCEPTED_RISK"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Cannot apply simulated remediation for REM-{remediation.id:03d}: linked finding "
                f"{remediation.finding.finding_code} is already {remediation.finding.status.replace('_', ' ')}."
            ),
        )
    if remediation.approval_status != "APPROVED":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Remediation must be APPROVED before simulated execution.",
        )
    if remediation.execution_status == "SUCCESS":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Remediation REM-{remediation.id:03d} has already completed simulated execution.",
        )

    now = datetime.now(timezone.utc)
    note = (payload.note or "").strip()
    finding_code = remediation.finding.finding_code if remediation.finding else "N/A"
    resource_name = (
        remediation.finding.resource.resource_name
        if remediation.finding and remediation.finding.resource
        else "Unknown Resource"
    )

    remediation.execution_status = "SUCCESS"
    remediation.executed_at = now
    base_result = (
        "Simulated remediation applied in local SQLite database only — no live AWS, Azure, or GCP resources were modified. "
        "Update supported simulated configuration and run a new security assessment to resolve the underlying finding."
    )
    remediation.execution_result = f"{base_result} Note: {note}" if note else base_result

    db.add(
        AuditLog(
            user_id=current_user.id,
            action="REMEDIATION_SIMULATION_APPLIED",
            entity_type="REMEDIATION_ACTION",
            entity_id=f"REM-{remediation.id:03d}",
            description=(
                f"Applied local simulation remediation for {finding_code} on {resource_name} "
                f"(SQLite record updated only; no live cloud changes)."
            ),
            metadata_json=json.dumps(
                {
                    "status": "SUCCESS",
                    "simulated": True,
                    "live_cloud_modified": False,
                    "finding_code": finding_code,
                    "note": note or None,
                }
            ),
            created_at=now,
        )
    )
    db.commit()
    remediation = _load_remediation_or_404(db, remediation_id)
    return _serialize_remediation(remediation)
