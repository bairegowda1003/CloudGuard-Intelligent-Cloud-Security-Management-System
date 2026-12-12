import json
from typing import Any
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models import (
    AuditLog,
    CloudAccount,
    CloudResource,
    RemediationAction,
    ScanRun,
    SecurityFinding,
)
from app.schemas.dashboard import (
    DashboardAnalyticsResponse,
    DashboardSummaryResponse,
    RecentActivityItem,
    RecentFindingItem,
    ResourceSecurityOverviewPoint,
    RiskTrendPoint,
    SeverityCountPoint,
)

RESOURCE_TYPE_LABELS = {
    "S3_BUCKET": "S3 Buckets",
    "IAM_USER": "IAM Users",
    "IAM_POLICY": "IAM Policies",
    "EC2_INSTANCE": "EC2 Instances",
    "SECURITY_GROUP": "Security Groups",
}


def safe_json_loads(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {"value": parsed}
    except json.JSONDecodeError:
        return {}


def get_dashboard_summary(db: Session) -> DashboardSummaryResponse:
    total_resources = db.query(func.count(CloudResource.id)).scalar() or 0
    secure_resources = (
        db.query(func.count(CloudResource.id))
        .filter(CloudResource.security_status == "SECURE")
        .scalar()
        or 0
    )
    misconfigured_resources = max(0, total_resources - secure_resources)

    open_statuses = ("OPEN", "IN_PROGRESS")
    severity_counts = dict(
        db.query(SecurityFinding.severity, func.count(SecurityFinding.id))
        .filter(SecurityFinding.status.in_(open_statuses))
        .group_by(SecurityFinding.severity)
        .all()
    )
    critical_findings = severity_counts.get("CRITICAL", 0)
    high_findings = severity_counts.get("HIGH", 0)
    medium_findings = severity_counts.get("MEDIUM", 0)
    low_findings = severity_counts.get("LOW", 0)
    open_findings = critical_findings + high_findings + medium_findings + low_findings

    latest_scan = db.query(ScanRun).order_by(ScanRun.started_at.desc()).first()
    pending_remediations = (
        db.query(func.count(RemediationAction.id))
        .filter(RemediationAction.approval_status == "PENDING")
        .scalar()
        or 0
    )

    # Calculate deterministic posture score from seeded resources & findings
    if total_resources == 0:
        security_score = 100.0
    else:
        penalty = (
            critical_findings * 9.0
            + high_findings * 4.5
            + medium_findings * 2.0
            + low_findings * 0.75
        )
        security_score = round(max(12.0, min(100.0, 100.0 - penalty)), 1)

    account = db.query(CloudAccount).first()
    connection_status = (
        account.connection_status if account else settings.CLOUD_CONNECTION_STATUS
    )

    return DashboardSummaryResponse(
        environment_mode=settings.ENVIRONMENT_MODE,
        cloud_connection_status=connection_status,
        is_simulated_data=True,
        total_resources=total_resources,
        secure_resources=secure_resources,
        misconfigured_resources=misconfigured_resources,
        critical_findings=critical_findings,
        high_findings=high_findings,
        medium_findings=medium_findings,
        low_findings=low_findings,
        open_findings=open_findings,
        security_score=security_score,
        last_scan_at=latest_scan.completed_at or latest_scan.started_at if latest_scan else None,
        pending_remediations=pending_remediations,
    )


def get_dashboard_analytics(db: Session) -> DashboardAnalyticsResponse:
    # 1. Active findings by severity (consistent with dashboard summary open_findings)
    open_statuses = ("OPEN", "IN_PROGRESS")
    raw_sev = dict(
        db.query(SecurityFinding.severity, func.count(SecurityFinding.id))
        .filter(SecurityFinding.status.in_(open_statuses))
        .group_by(SecurityFinding.severity)
        .all()
    )
    findings_by_severity = [
        SeverityCountPoint(severity=sev, count=raw_sev.get(sev, 0))
        for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW")
    ]

    # 2. Risk Trend across historical seeded scan runs (oldest to newest)
    scans = db.query(ScanRun).order_by(ScanRun.started_at.asc()).all()
    risk_trend: list[RiskTrendPoint] = []
    for scan in scans:
        weighted_risk = (
            scan.critical_findings * 12
            + scan.high_findings * 7
            + scan.medium_findings * 4
            + scan.low_findings * 1.5
        )
        normalized_risk = round(min(100.0, weighted_risk), 1)
        risk_trend.append(
            RiskTrendPoint(
                scan_name=scan.scan_name,
                date=scan.started_at.strftime("%b %d"),
                risk_score=normalized_risk,
                total_findings=scan.total_findings,
                critical_findings=scan.critical_findings,
            )
        )

    # 3. Resource Security Overview grouped by resource_type
    resources = db.query(CloudResource).all()
    overview_map: dict[str, dict[str, int]] = {
        key: {"secure": 0, "at_risk": 0} for key in RESOURCE_TYPE_LABELS
    }
    for res in resources:
        bucket = overview_map.setdefault(res.resource_type, {"secure": 0, "at_risk": 0})
        if res.security_status == "SECURE":
            bucket["secure"] += 1
        else:
            bucket["at_risk"] += 1

    resource_security_overview = [
        ResourceSecurityOverviewPoint(
            resource_type=rtype,
            label=RESOURCE_TYPE_LABELS.get(rtype, rtype),
            secure=counts["secure"],
            at_risk=counts["at_risk"],
        )
        for rtype, counts in overview_map.items()
    ]

    # 4. Recent Security Findings (top 6 most recent)
    recent_finding_rows = (
        db.query(SecurityFinding)
        .options(joinedload(SecurityFinding.resource))
        .order_by(SecurityFinding.detected_at.desc())
        .limit(6)
        .all()
    )
    recent_findings = [
        RecentFindingItem(
            id=f.id,
            finding_code=f.finding_code,
            source=f.source,
            rule_id=f.rule_id,
            title=f.title,
            resource_name=f.resource.resource_name if f.resource else "Unknown",
            resource_type=f.resource.resource_type if f.resource else "UNKNOWN",
            category=f.category,
            severity=f.severity,
            risk_score=f.risk_score,
            status=f.status,
            detected_at=f.detected_at,
        )
        for f in recent_finding_rows
    ]

    # 5. Recent Activity Feed combining latest resources, findings, scans, and audit actions
    activities: list[RecentActivityItem] = []

    latest_audit = (
        db.query(AuditLog)
        .options(joinedload(AuditLog.user))
        .order_by(AuditLog.created_at.desc())
        .limit(4)
        .all()
    )
    for log in latest_audit:
        meta = safe_json_loads(log.metadata_json)
        activities.append(
            RecentActivityItem(
                id=f"audit-{log.id}",
                activity_type="ADMIN_ACTION",
                title=log.action.replace("_", " ").title(),
                description=log.description,
                actor=log.user.full_name if log.user else "System",
                status=str(meta.get("status", "SUCCESS")),
                timestamp=log.created_at,
            )
        )

    latest_scans = db.query(ScanRun).order_by(ScanRun.started_at.desc()).limit(2).all()
    for scan in latest_scans:
        activities.append(
            RecentActivityItem(
                id=f"scan-{scan.id}",
                activity_type="SCAN_RECORD",
                title=scan.scan_name,
                description=f"{scan.scan_type} across {scan.total_resources} simulated resources ({scan.total_findings} findings)",
                actor="Simulation Seed",
                status=scan.scan_status,
                timestamp=scan.completed_at or scan.started_at,
            )
        )

    latest_resources = (
        db.query(CloudResource).order_by(CloudResource.created_at.desc()).limit(2).all()
    )
    for res in latest_resources:
        activities.append(
            RecentActivityItem(
                id=f"resource-{res.id}",
                activity_type="RESOURCE_ADDED",
                title=f"Resource Indexed: {res.resource_name}",
                description=f"{RESOURCE_TYPE_LABELS.get(res.resource_type, res.resource_type)} in {res.region} ({res.environment})",
                actor="Simulation Inventory",
                status=res.security_status,
                timestamp=res.created_at,
            )
        )

    for f in recent_finding_rows[:2]:
        activities.append(
            RecentActivityItem(
                id=f"finding-{f.id}",
                activity_type="FINDING_RECORDED",
                title=f"{f.finding_code}: {f.title}",
                description=f"Severity {f.severity} on {f.resource.resource_name if f.resource else 'resource'}",
                actor="Seeded Assessment",
                status=f.status,
                timestamp=f.detected_at,
            )
        )

    activities.sort(key=lambda item: item.timestamp, reverse=True)

    return DashboardAnalyticsResponse(
        is_simulated_data=True,
        findings_by_severity=findings_by_severity,
        risk_trend=risk_trend,
        resource_security_overview=resource_security_overview,
        recent_findings=recent_findings,
        recent_activity=activities[:8],
    )
