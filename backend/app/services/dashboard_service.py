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
from app.services.audit_service import (
    as_utc_datetime,
    redact_sensitive_text,
    resolve_audit_actor,
    safe_parse_and_sanitize_metadata,
)
from app.services.risk_scoring_service import (
    calculate_scan_risk_index,
    get_posture_metrics,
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

    metrics = get_posture_metrics(db)
    sev_counts = metrics["severity_counts"]
    critical_findings = sev_counts.get("CRITICAL", 0)
    high_findings = sev_counts.get("HIGH", 0)
    medium_findings = sev_counts.get("MEDIUM", 0)
    low_findings = sev_counts.get("LOW", 0)
    open_findings = metrics["open_findings"]

    latest_scan = db.query(ScanRun).order_by(ScanRun.started_at.desc()).first()
    pending_remediations = (
        db.query(func.count(RemediationAction.id))
        .filter(RemediationAction.approval_status == "PENDING")
        .scalar()
        or 0
    )

    account = db.query(CloudAccount).first()
    connection_status = (
        account.connection_status if account else settings.CLOUD_CONNECTION_STATUS
    )

    return DashboardSummaryResponse(
        environment_mode=settings.ENVIRONMENT_MODE,
        cloud_connection_status=connection_status,
        is_simulated_data=True,
        scoring_source=metrics["scoring_source"],
        total_resources=total_resources,
        secure_resources=secure_resources,
        misconfigured_resources=misconfigured_resources,
        critical_findings=critical_findings,
        high_findings=high_findings,
        medium_findings=medium_findings,
        low_findings=low_findings,
        open_findings=open_findings,
        seeded_open_findings=metrics["seeded_open_findings"],
        engine_open_findings=metrics["engine_open_findings"],
        priority_distribution=metrics["priority_counts"],
        security_score=metrics["security_score"],
        last_scan_at=latest_scan.completed_at or latest_scan.started_at if latest_scan else None,
        pending_remediations=pending_remediations,
    )


def get_dashboard_analytics(db: Session) -> DashboardAnalyticsResponse:
    # 1. Active findings by severity from authoritative source (matches dashboard summary)
    metrics = get_posture_metrics(db)
    auth_source = metrics["scoring_source"]
    raw_sev = metrics["severity_counts"]
    findings_by_severity = [
        SeverityCountPoint(severity=sev, count=raw_sev.get(sev, 0))
        for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW")
    ]

    # 2. Risk Trend across historical scan runs (oldest to newest) using unified scan risk index
    scans = db.query(ScanRun).order_by(ScanRun.started_at.asc()).all()
    risk_trend: list[RiskTrendPoint] = []
    for scan in scans:
        normalized_risk = calculate_scan_risk_index(
            total_resources=scan.total_resources,
            critical=scan.critical_findings,
            high=scan.high_findings,
            medium=scan.medium_findings,
            low=scan.low_findings,
        )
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

    # 4. Top-priority Security Findings (authoritative source, ordered by priority & score)
    recent_finding_rows = (
        db.query(SecurityFinding)
        .options(joinedload(SecurityFinding.resource))
        .filter(
            SecurityFinding.source == auth_source,
            SecurityFinding.status.in_(("OPEN", "IN_PROGRESS")),
        )
        .order_by(
            SecurityFinding.priority_rank.asc(),
            SecurityFinding.risk_score.desc(),
            SecurityFinding.detected_at.desc(),
        )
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
            priority=f.priority,
            priority_rank=f.priority_rank,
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
        meta = safe_parse_and_sanitize_metadata(log.metadata_json)
        is_auth = (
            log.entity_type == "AUTH_SESSION"
            or log.action.upper().startswith("AUTH_")
            or "UNAUTHORIZED" in log.action.upper()
        )
        actor_name, _ = resolve_audit_actor(
            log.user,
            meta,
            action=log.action,
            default_system="Unauthenticated Client" if is_auth else "System",
        )
        activities.append(
            RecentActivityItem(
                id=f"audit-{log.id}",
                activity_type="ADMIN_ACTION",
                title=log.action.replace("_", " ").title(),
                description=redact_sensitive_text(log.description),
                actor=actor_name,
                status=str(meta.get("status", "SUCCESS")).upper(),
                timestamp=as_utc_datetime(log.created_at),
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
                timestamp=as_utc_datetime(scan.completed_at or scan.started_at),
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
                timestamp=as_utc_datetime(res.created_at),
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
                timestamp=as_utc_datetime(f.detected_at),
            )
        )

    activities.sort(key=lambda item: item.timestamp, reverse=True)

    return DashboardAnalyticsResponse(
        is_simulated_data=True,
        scoring_source=auth_source,
        priority_distribution=metrics["priority_counts"],
        findings_by_severity=findings_by_severity,
        risk_trend=risk_trend,
        resource_security_overview=resource_security_overview,
        recent_findings=recent_findings,
        recent_activity=activities[:8],
    )
