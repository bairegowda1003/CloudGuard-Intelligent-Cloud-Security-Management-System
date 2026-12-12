from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import (
    CloudResource,
    RemediationAction,
    ScanRun,
    SecurityFinding,
    User,
)
from app.schemas.report import (
    ReportComplianceSummary,
    ReportFindingRow,
    ReportRemediationRow,
    ReportRemediationSummary,
    ReportResourceRow,
    ReportResourceTypeSummary,
    ReportSeveritySummary,
    ReportsOverviewResponse,
)
from app.services.compliance_service import get_compliance_report_payload
from app.services.dashboard_service import RESOURCE_TYPE_LABELS, get_dashboard_summary

router = APIRouter(
    prefix="/reports",
    tags=["Reports"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/overview", response_model=ReportsOverviewResponse)
def get_reports_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportsOverviewResponse:
    """Compile a live SQLite security report overview for UI rendering and CSV/PDF export."""
    summary = get_dashboard_summary(db)

    resources_raw = db.query(CloudResource).order_by(CloudResource.id.asc()).all()
    findings_raw = (
        db.query(SecurityFinding)
        .options(joinedload(SecurityFinding.resource))
        .order_by(SecurityFinding.risk_score.desc(), SecurityFinding.detected_at.desc())
        .all()
    )
    remediations_raw = (
        db.query(RemediationAction)
        .options(
            joinedload(RemediationAction.finding).joinedload(SecurityFinding.resource),
            joinedload(RemediationAction.approver),
        )
        .order_by(RemediationAction.created_at.desc())
        .all()
    )
    scans_raw = db.query(ScanRun).order_by(ScanRun.started_at.desc()).all()

    resource_counts: dict[str, dict[str, int]] = {
        key: {"total": 0, "secure": 0, "misconfigured": 0}
        for key in RESOURCE_TYPE_LABELS
    }
    for res in resources_raw:
        bucket = resource_counts.setdefault(
            res.resource_type, {"total": 0, "secure": 0, "misconfigured": 0}
        )
        bucket["total"] += 1
        if res.security_status == "SECURE":
            bucket["secure"] += 1
        else:
            bucket["misconfigured"] += 1

    resource_breakdown = [
        ReportResourceTypeSummary(
            resource_type=rtype,
            total=counts["total"],
            secure=counts["secure"],
            misconfigured=counts["misconfigured"],
        )
        for rtype, counts in resource_counts.items()
    ]

    finding_summary = ReportSeveritySummary(
        total=len(findings_raw),
        open=sum(1 for f in findings_raw if f.status == "OPEN"),
        in_progress=sum(1 for f in findings_raw if f.status == "IN_PROGRESS"),
        resolved=sum(1 for f in findings_raw if f.status == "RESOLVED"),
        accepted_risk=sum(1 for f in findings_raw if f.status == "ACCEPTED_RISK"),
        critical=sum(1 for f in findings_raw if f.severity == "CRITICAL"),
        high=sum(1 for f in findings_raw if f.severity == "HIGH"),
        medium=sum(1 for f in findings_raw if f.severity == "MEDIUM"),
        low=sum(1 for f in findings_raw if f.severity == "LOW"),
    )

    remediation_summary = ReportRemediationSummary(
        total=len(remediations_raw),
        pending=sum(1 for r in remediations_raw if r.approval_status == "PENDING"),
        approved_awaiting=sum(
            1
            for r in remediations_raw
            if r.approval_status == "APPROVED" and r.execution_status != "SUCCESS"
        ),
        completed_simulated=sum(
            1 for r in remediations_raw if r.execution_status == "SUCCESS"
        ),
        rejected=sum(1 for r in remediations_raw if r.approval_status == "REJECTED"),
    )

    latest_scan = scans_raw[0] if scans_raw else None
    compliance_payload = get_compliance_report_payload(db)

    return ReportsOverviewResponse(
        generated_at=datetime.now(timezone.utc),
        generated_by=f"{current_user.full_name} ({current_user.email})",
        environment_mode=summary.environment_mode,
        cloud_connection_status=summary.cloud_connection_status,
        is_simulated=True,
        security_score=summary.security_score,
        total_resources=summary.total_resources,
        secure_resources=summary.secure_resources,
        misconfigured_resources=summary.misconfigured_resources,
        total_scans=len(scans_raw),
        latest_scan_name=latest_scan.scan_name if latest_scan else None,
        latest_scan_at=latest_scan.started_at if latest_scan else None,
        resource_breakdown=resource_breakdown,
        finding_summary=finding_summary,
        remediation_summary=remediation_summary,
        resources=[
            ReportResourceRow(
                id=r.id,
                resource_name=r.resource_name,
                resource_type=r.resource_type,
                resource_identifier=r.resource_identifier,
                region=r.region,
                environment=r.environment,
                security_status=r.security_status,
                updated_at=r.updated_at,
            )
            for r in resources_raw
        ],
        findings=[
            ReportFindingRow(
                finding_code=f.finding_code,
                title=f.title,
                resource_name=f.resource.resource_name if f.resource else "Unknown",
                resource_type=f.resource.resource_type if f.resource else "UNKNOWN",
                category=f.category,
                severity=f.severity,
                risk_score=f.risk_score,
                status=f.status,
                recommendation=f.recommendation,
                detected_at=f.detected_at,
            )
            for f in findings_raw
        ],
        remediations=[
            ReportRemediationRow(
                id=r.id,
                finding_code=r.finding.finding_code if r.finding else "N/A",
                finding_severity=r.finding.severity if r.finding else "MEDIUM",
                resource_name=r.finding.resource.resource_name
                if r.finding and r.finding.resource
                else "Unknown",
                proposed_action=r.proposed_action,
                approval_status=r.approval_status,
                execution_status=r.execution_status,
                approved_by_name=r.approver.full_name if r.approver else None,
                execution_result=r.execution_result,
                created_at=r.created_at,
            )
            for r in remediations_raw
        ],
        compliance_summary=ReportComplianceSummary(**compliance_payload),
    )
