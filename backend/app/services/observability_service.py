from datetime import datetime, timedelta, timezone
import json
import math
from typing import Any

from sqlalchemy import func, text
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.engine.rules import get_all_rules
from app.models import (
    AuditLog,
    CloudAccount,
    CloudResource,
    RemediationAction,
    ScanFindingEvent,
    ScanRuleResult,
    ScanRun,
    SecurityFinding,
)
from app.services.audit_service import (
    as_utc_datetime,
    redact_sensitive_text,
    resolve_audit_actor,
    safe_parse_and_sanitize_metadata,
    sanitize_audit_metadata,
)
from app.services.compliance_service import get_compliance_overview
from app.services.risk_scoring_service import (
    calculate_scan_risk_index,
    get_posture_metrics,
)

MONITORING_NOTICE = "LOCAL_SIMULATION – SIMULATED TELEMETRY ONLY (NO LIVE CLOUD STREAMING)"

_ALERT_SEVERITY_RANK = {
    "CRITICAL": 1,
    "HIGH": 2,
    "WARNING": 3,
    "MEDIUM": 4,
    "INFO": 5,
    "LOW": 6,
}


def _as_utc(dt: datetime | None) -> datetime:
    return as_utc_datetime(dt)


def _safe_json_dict(raw: str | None) -> dict[str, Any]:
    return safe_parse_and_sanitize_metadata(raw)


def _sanitize_metadata(data: Any) -> Any:
    """Recursively remove/redact sensitive keys before exposing event metadata."""
    return sanitize_audit_metadata(data)


def _classify_audit_event(action: str, entity_type: str, meta: dict[str, Any]) -> tuple[str, str]:
    upper = (action or "").upper()
    status_val = str(meta.get("status", "")).upper()

    if (
        upper.startswith("AUTH_")
        or entity_type == "AUTH_SESSION"
        or "LOGIN" in upper
        or "LOGOUT" in upper
        or "UNAUTHORIZED" in upper
    ):
        if upper == "AUTH_TOKEN_EXPIRED":
            return "WARNING", "AUTH"
        if (
            "FAIL" in upper
            or "INVALID" in upper
            or "REVOKED" in upper
            or "RATE_LIMITED" in upper
            or "UNAUTHORIZED" in upper
            or status_val in ("FAILED", "DENIED")
        ):
            return "HIGH", "AUTH"
        return "INFO", "AUTH"

    if "FAILED" in upper or status_val == "FAILED":
        return "HIGH", "ASSESSMENT" if "SCAN" in upper else "SYSTEM"
    if upper == "SIMULATED_RESOURCE_CONFIGURATION_UPDATED":
        return "WARNING", "CONFIG_CHANGE"
    if upper.startswith("REMEDIATION_"):
        if "REJECTED" in upper:
            return "INFO", "REMEDIATION"
        return "INFO", "REMEDIATION"
    if "ASSESSMENT" in upper or "SCAN" in upper:
        return "INFO", "ASSESSMENT"
    if "FINDING" in upper or entity_type == "SECURITY_FINDING":
        return "WARNING", "FINDING_LIFECYCLE"
    if "AUTH" in upper:
        return "HIGH" if "FAIL" in upper else "INFO", "AUTH"
    return "INFO", "SYSTEM"


def _read_alembic_revision(db: Session) -> str:
    try:
        rev = db.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).scalar()
        return str(rev) if rev else "untracked"
    except Exception:
        return "test-ephemeral"


def _build_historical_trends(db: Session) -> list[dict[str, Any]]:
    scans = (
        db.query(ScanRun)
        .order_by(ScanRun.started_at.asc(), ScanRun.id.asc())
        .all()
    )
    if not scans:
        return []

    rule_counts_by_scan = dict(
        db.query(ScanRuleResult.scan_run_id, func.count(ScanRuleResult.id))
        .group_by(ScanRuleResult.scan_run_id)
        .all()
    )

    trends: list[dict[str, Any]] = []
    for scan in scans:
        summary = _safe_json_dict(scan.summary_json)
        # Reuse central P5 scan risk index calculation
        risk_index = calculate_scan_risk_index(
            total_resources=scan.total_resources,
            critical=scan.critical_findings,
            high=scan.high_findings,
            medium=scan.medium_findings,
            low=scan.low_findings,
        )

        raw_posture = summary.get("posture_score")
        if isinstance(raw_posture, (int, float)) and not isinstance(raw_posture, bool):
            posture_score = round(float(raw_posture), 1)
        elif scan.total_resources <= 0:
            posture_score = 100.0
        else:
            posture_score = round(max(0.0, min(100.0, 100.0 - risk_index)), 1)

        compliance_pct: float | None = None
        if rule_counts_by_scan.get(scan.id, 0) > 0:
            comp_overview = get_compliance_overview(db, scan_id=scan.id)
            compliance_pct = comp_overview["overall_compliance_percentage"]

        trends.append(
            {
                "scan_id": scan.id,
                "scan_name": scan.scan_name,
                "scan_source": scan.scan_source,
                "scan_status": scan.scan_status,
                "timestamp": _as_utc(scan.completed_at or scan.started_at),
                "date": _as_utc(scan.started_at).strftime("%b %d"),
                "security_posture": posture_score,
                "risk_index": risk_index,
                "compliance_percentage": compliance_pct,
                "total_resources": scan.total_resources,
                "total_findings": scan.total_findings,
                "critical_findings": scan.critical_findings,
            }
        )
    return trends


def list_active_alerts(
    db: Session,
    *,
    severity: str | None = None,
    category: str | None = None,
) -> dict[str, Any]:
    """
    Build active security alerts strictly from real SQLite state (no fake alerts).
    Covers: open ENGINE P1/Critical findings, failed assessments, simulated config
    changes, and pending remediation proposals.
    """
    alerts: list[dict[str, Any]] = []

    # 1. Open ENGINE P1 / Critical findings (never mix SEEDED demo data into alerts)
    p1_findings = (
        db.query(SecurityFinding)
        .options(joinedload(SecurityFinding.resource))
        .filter(
            SecurityFinding.source == "ENGINE",
            SecurityFinding.status.in_(("OPEN", "IN_PROGRESS")),
            (SecurityFinding.priority == "P1") | (SecurityFinding.severity == "CRITICAL"),
        )
        .order_by(SecurityFinding.risk_score.desc(), SecurityFinding.detected_at.desc())
        .all()
    )
    for f in p1_findings:
        res_name = f.resource.resource_name if f.resource else f"Resource #{f.resource_id}"
        alerts.append(
            {
                "alert_id": f"finding-{f.finding_code}",
                "severity": "CRITICAL" if f.severity == "CRITICAL" else "HIGH",
                "category": "CRITICAL_FINDING",
                "source": "ENGINE",
                "title": f"{f.priority} Exposure: {f.title}",
                "description": (
                    f"{f.finding_code} ({f.rule_id or 'ENGINE'}) on {res_name} — "
                    f"Risk {f.risk_score:.1f}/10 ({f.status})."
                ),
                "resource_id": f.resource_id,
                "resource_name": res_name,
                "entity_code": f.finding_code,
                "route": "/findings",
                "timestamp": _as_utc(f.last_detected_at or f.detected_at),
                "is_simulated": True,
            }
        )

    # 2. Failed assessment runs
    failed_scans = (
        db.query(ScanRun)
        .filter(ScanRun.scan_status == "FAILED")
        .order_by(ScanRun.started_at.desc())
        .limit(5)
        .all()
    )
    for sc in failed_scans:
        alerts.append(
            {
                "alert_id": f"scan-failed-{sc.id}",
                "severity": "HIGH",
                "category": "ASSESSMENT_FAILURE",
                "source": sc.scan_source,
                "title": f"Assessment Failed: {sc.scan_name}",
                "description": sc.error_message or "Simulated assessment execution failed.",
                "resource_id": None,
                "resource_name": None,
                "entity_code": sc.scan_name,
                "route": "/scans",
                "timestamp": _as_utc(sc.completed_at or sc.started_at),
                "is_simulated": True,
            }
        )

    # 3. Pending remediation proposals (highlight clearly if linked finding is already RESOLVED)
    pending_rems = (
        db.query(RemediationAction)
        .options(joinedload(RemediationAction.finding).joinedload(SecurityFinding.resource))
        .filter(RemediationAction.approval_status == "PENDING")
        .order_by(RemediationAction.created_at.desc())
        .all()
    )
    for rem in pending_rems:
        f = rem.finding
        res_name = f.resource.resource_name if f and f.resource else "Simulated Resource"
        finding_code = f.finding_code if f else "N/A"
        is_resolved = bool(f and f.status in ("RESOLVED", "ACCEPTED_RISK"))
        sev = (
            "INFO"
            if is_resolved
            else ("HIGH" if f and (f.severity == "CRITICAL" or f.priority == "P1") else "WARNING")
        )
        alerts.append(
            {
                "alert_id": f"remediation-pending-{rem.id}",
                "severity": sev,
                "category": "REMEDIATION_PENDING",
                "source": f.source if f else "SIMULATED",
                "title": (
                    f"Obsolete Pending Proposal REM-{rem.id:03d}"
                    if is_resolved
                    else f"Pending Remediation Approval REM-{rem.id:03d}"
                ),
                "description": (
                    f"Linked finding {finding_code} on {res_name} is {f.status} — no action needed."
                    if is_resolved
                    else f"{finding_code} on {res_name}: {rem.proposed_action}"
                ),
                "resource_id": f.resource_id if f else None,
                "resource_name": res_name,
                "entity_code": f"REM-{rem.id:03d}",
                "route": "/remediation",
                "timestamp": _as_utc(rem.created_at),
                "is_simulated": True,
            }
        )

    # 4. Simulated configuration changes recorded in Audit Logs
    cfg_logs = (
        db.query(AuditLog)
        .filter(AuditLog.action == "SIMULATED_RESOURCE_CONFIGURATION_UPDATED")
        .order_by(AuditLog.created_at.desc())
        .limit(5)
        .all()
    )
    for log in cfg_logs:
        meta = _sanitize_metadata(_safe_json_dict(log.metadata_json))
        res_id = meta.get("resource_id") if isinstance(meta.get("resource_id"), int) else None
        res_name = str(meta.get("resource_name", log.entity_id))
        alerts.append(
            {
                "alert_id": f"config-change-{log.id}",
                "severity": "INFO",
                "category": "CONFIG_CHANGE",
                "source": "SIMULATION_EDITOR",
                "title": f"Simulated Config Changed: {res_name}",
                "description": redact_sensitive_text(log.description),
                "resource_id": res_id,
                "resource_name": res_name,
                "entity_code": log.entity_id,
                "route": "/resources",
                "timestamp": _as_utc(log.created_at),
                "is_simulated": True,
            }
        )

    # 5. Recent authentication & unauthorized access failures (grouped by action to avoid alert floods)
    auth_cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    recent_auth_failures = (
        db.query(AuditLog)
        .filter(
            AuditLog.action.in_(
                (
                    "AUTH_LOGIN_FAILED",
                    "AUTH_LOGIN_RATE_LIMITED",
                    "AUTH_TOKEN_INVALID",
                    "AUTH_TOKEN_REVOKED",
                    "AUTH_UNAUTHORIZED_ACCESS",
                )
            ),
            AuditLog.created_at >= auth_cutoff,
        )
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .all()
    )
    grouped_auth: dict[str, list[AuditLog]] = {}
    for auth_log in recent_auth_failures:
        grouped_auth.setdefault(auth_log.action, []).append(auth_log)

    auth_titles = {
        "AUTH_LOGIN_FAILED": "Failed Login Attempts",
        "AUTH_LOGIN_RATE_LIMITED": "Login Rate Limit Triggered",
        "AUTH_TOKEN_INVALID": "Invalid JWT Token Rejections",
        "AUTH_TOKEN_REVOKED": "Revoked JWT Reuse Attempts",
        "AUTH_UNAUTHORIZED_ACCESS": "Unauthorized API Access Attempts",
    }
    for action_name, rows in grouped_auth.items():
        latest = rows[0]
        latest_meta = _sanitize_metadata(_safe_json_dict(latest.metadata_json))
        client_ip = str(latest_meta.get("client_ip", "local"))
        req_path = str(latest_meta.get("request_path", "/api"))
        count = len(rows)
        sev = "CRITICAL" if action_name == "AUTH_LOGIN_FAILED" and count >= 5 else "HIGH"
        alerts.append(
            {
                "alert_id": f"auth-{action_name.lower()}",
                "severity": sev,
                "category": "AUTH",
                "source": "AUTH_AUDITOR",
                "title": f"{auth_titles.get(action_name, action_name)} ({count})",
                "description": redact_sensitive_text(
                    f"Detected {count} event(s) in the last 24h from {client_ip} targeting {req_path}."
                ),
                "resource_id": None,
                "resource_name": None,
                "entity_code": action_name,
                "route": "/audit-logs",
                "timestamp": _as_utc(latest.created_at),
                "is_simulated": True,
            }
        )

    alerts.sort(
        key=lambda a: (
            _ALERT_SEVERITY_RANK.get(a["severity"], 99),
            -_as_utc(a["timestamp"]).timestamp(),
        )
    )

    counts = {
        "total": len(alerts),
        "critical": sum(1 for a in alerts if a["severity"] == "CRITICAL"),
        "high": sum(1 for a in alerts if a["severity"] == "HIGH"),
        "warning": sum(1 for a in alerts if a["severity"] == "WARNING"),
        "info": sum(1 for a in alerts if a["severity"] == "INFO"),
    }

    filtered = alerts
    if severity and severity != "ALL":
        filtered = [a for a in filtered if a["severity"] == severity.upper()]
    if category and category != "ALL":
        filtered = [a for a in filtered if a["category"] == category.upper()]

    return {
        "environment_notice": MONITORING_NOTICE,
        "summary": counts,
        "total": len(filtered),
        "alerts": filtered,
    }


def list_security_events(
    db: Session,
    *,
    search: str | None = None,
    severity: str | None = None,
    category: str | None = None,
    source: str | None = None,
    include_redetected: bool = False,
    page: int = 1,
    page_size: int = 25,
) -> dict[str, Any]:
    """
    Aggregate unified, read-only security events from AuditLog, ScanFindingEvent,
    and ScanRun without mutating or duplicating SQLite rows.
    Excludes noisy RE_DETECTED events by default unless include_redetected=True.
    """
    events: list[dict[str, Any]] = []

    # 1. AuditLog records
    audit_rows = (
        db.query(AuditLog)
        .options(joinedload(AuditLog.user))
        .order_by(AuditLog.created_at.desc())
        .all()
    )
    for log in audit_rows:
        meta = _sanitize_metadata(_safe_json_dict(log.metadata_json))
        ev_sev, ev_cat = _classify_audit_event(log.action, log.entity_type, meta)
        actor_name, _ = resolve_audit_actor(
            log.user,
            meta,
            action=log.action,
            default_system="Unauthenticated Client" if ev_cat == "AUTH" else "System",
        )
        res_name = meta.get("resource_name")
        res_id = meta.get("resource_id") if isinstance(meta.get("resource_id"), int) else None
        events.append(
            {
                "event_id": f"audit-{log.id}",
                "event_source": "AUDIT_LOG",
                "event_type": log.action,
                "severity": ev_sev,
                "category": ev_cat,
                "title": log.action.replace("_", " ").title(),
                "description": redact_sensitive_text(log.description),
                "actor": actor_name,
                "resource_id": res_id,
                "resource_name": str(res_name) if res_name else None,
                "entity_type": log.entity_type,
                "entity_id": log.entity_id,
                "details": meta,
                "timestamp": _as_utc(log.created_at),
                "is_simulated": True,
            }
        )

    # 2. ScanFindingEvent records (avoid flooding with RE_DETECTED unless explicitly requested)
    sfe_query = (
        db.query(ScanFindingEvent)
        .options(
            joinedload(ScanFindingEvent.finding).joinedload(SecurityFinding.resource),
            joinedload(ScanFindingEvent.scan_run),
        )
    )
    if not include_redetected:
        sfe_query = sfe_query.filter(ScanFindingEvent.event_type != "RE_DETECTED")
    for sfe in sfe_query.order_by(ScanFindingEvent.created_at.desc()).all():
        finding = sfe.finding
        scan = sfe.scan_run
        res = finding.resource if finding else None
        ev_sev = "INFO" if sfe.event_type == "RESOLVED" else (finding.severity if finding else "MEDIUM")
        events.append(
            {
                "event_id": f"finding-event-{sfe.id}",
                "event_source": "SCAN_FINDING_EVENT",
                "event_type": sfe.event_type,
                "severity": ev_sev,
                "category": "FINDING_LIFECYCLE",
                "title": (
                    f"{finding.finding_code if finding else 'Finding'} "
                    f"{sfe.event_type.replace('_', ' ').title()}"
                ),
                "description": (
                    f"{finding.title if finding else 'Security finding'} on "
                    f"{res.resource_name if res else 'resource'} "
                    f"(scan {scan.scan_name if scan else sfe.scan_run_id})."
                ),
                "actor": "Assessment Engine",
                "resource_id": finding.resource_id if finding else None,
                "resource_name": res.resource_name if res else None,
                "entity_type": "SECURITY_FINDING",
                "entity_id": finding.finding_code if finding else str(sfe.finding_id),
                "details": {
                    "scan_name": scan.scan_name if scan else None,
                    "rule_id": finding.rule_id if finding else None,
                    "finding_status": finding.status if finding else None,
                    "event_type": sfe.event_type,
                    "simulated": True,
                },
                "timestamp": _as_utc(sfe.created_at),
                "is_simulated": True,
            }
        )

    # 3. ScanRun telemetry records
    scan_rows = db.query(ScanRun).order_by(ScanRun.started_at.desc()).all()
    for sc in scan_rows:
        ev_sev = "CRITICAL" if sc.scan_status == "FAILED" else "INFO"
        events.append(
            {
                "event_id": f"scan-run-{sc.id}",
                "event_source": "SCAN_RUN",
                "event_type": f"SCAN_{sc.scan_status}",
                "severity": ev_sev,
                "category": "ASSESSMENT",
                "title": f"Scan {sc.scan_name} ({sc.scan_status})",
                "description": (
                    sc.error_message
                    if sc.scan_status == "FAILED" and sc.error_message
                    else (
                        f"{sc.scan_type} ({sc.scan_source}): {sc.total_resources} resources, "
                        f"{sc.total_rules_evaluated} rule checks, {sc.total_findings} findings "
                        f"({sc.new_findings_count} new, {sc.resolved_findings_count} resolved)."
                    )
                ),
                "actor": "Assessment Engine" if sc.scan_source == "ASSESSMENT_ENGINE" else "Simulation Seed",
                "resource_id": None,
                "resource_name": None,
                "entity_type": "SCAN_RUN",
                "entity_id": sc.scan_name,
                "details": {
                    "scan_source": sc.scan_source,
                    "scan_status": sc.scan_status,
                    "total_resources": sc.total_resources,
                    "total_rules_evaluated": sc.total_rules_evaluated,
                    "total_findings": sc.total_findings,
                    "not_assessed_count": sc.not_assessed_count,
                    "simulated": True,
                },
                "timestamp": _as_utc(sc.completed_at or sc.started_at),
                "is_simulated": True,
            }
        )

    # Apply filters
    if search:
        q = search.strip().lower()
        events = [
            e
            for e in events
            if q in e["title"].lower()
            or q in e["description"].lower()
            or q in e["event_type"].lower()
            or q in e["entity_id"].lower()
            or (e["resource_name"] and q in e["resource_name"].lower())
        ]
    if severity and severity != "ALL":
        events = [e for e in events if e["severity"] == severity.upper()]
    if category and category != "ALL":
        events = [e for e in events if e["category"] == category.upper()]
    if source and source != "ALL":
        events = [e for e in events if e["event_source"] == source.upper()]

    events.sort(key=lambda e: (-_as_utc(e["timestamp"]).timestamp(), e["event_id"]))

    total = len(events)
    total_pages = max(1, math.ceil(total / page_size))
    start = (page - 1) * page_size
    items = events[start : start + page_size]

    return {
        "environment_notice": MONITORING_NOTICE,
        "include_redetected": include_redetected,
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


def get_monitoring_overview(db: Session) -> dict[str, Any]:
    """
    Compile high-level observability snapshot reusing P5 risk scoring,
    P6 compliance service, and P7 remediation records without duplicate formulas.
    """
    posture = get_posture_metrics(db)
    compliance = get_compliance_overview(db)
    alerts_data = list_active_alerts(db)

    latest_scan = (
        db.query(ScanRun)
        .filter(ScanRun.scan_source == "ASSESSMENT_ENGINE")
        .order_by(ScanRun.started_at.desc(), ScanRun.id.desc())
        .first()
    )
    if latest_scan is None:
        latest_scan = db.query(ScanRun).order_by(ScanRun.started_at.desc(), ScanRun.id.desc()).first()

    if latest_scan:
        risk_index = calculate_scan_risk_index(
            total_resources=latest_scan.total_resources,
            critical=latest_scan.critical_findings,
            high=latest_scan.high_findings,
            medium=latest_scan.medium_findings,
            low=latest_scan.low_findings,
        )
    else:
        risk_index = posture["average_resource_risk"]

    pending_remediations = (
        db.query(func.count(RemediationAction.id))
        .filter(RemediationAction.approval_status == "PENDING")
        .scalar()
        or 0
    )

    account = db.query(CloudAccount).first()
    connection_status = account.connection_status if account else settings.CLOUD_CONNECTION_STATUS

    # Database & service telemetry (authenticated only)
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    counts = {
        "cloud_resources": db.query(func.count(CloudResource.id)).scalar() or 0,
        "security_findings": db.query(func.count(SecurityFinding.id)).scalar() or 0,
        "scan_runs": db.query(func.count(ScanRun.id)).scalar() or 0,
        "scan_finding_events": db.query(func.count(ScanFindingEvent.id)).scalar() or 0,
        "scan_rule_results": db.query(func.count(ScanRuleResult.id)).scalar() or 0,
        "remediation_actions": db.query(func.count(RemediationAction.id)).scalar() or 0,
        "audit_logs": db.query(func.count(AuditLog.id)).scalar() or 0,
    }

    sev = posture["severity_counts"]
    return {
        "environment_notice": MONITORING_NOTICE,
        "environment_mode": settings.ENVIRONMENT_MODE,
        "cloud_connection_status": connection_status,
        "is_simulated": True,
        "scoring_source": posture["scoring_source"],
        "security_posture": posture["security_score"],
        "risk_index": risk_index,
        "average_resource_risk": posture["average_resource_risk"],
        "open_findings_count": posture["open_findings"],
        "open_critical_findings": sev.get("CRITICAL", 0),
        "open_high_findings": sev.get("HIGH", 0),
        "open_medium_findings": sev.get("MEDIUM", 0),
        "open_low_findings": sev.get("LOW", 0),
        "priority_distribution": posture["priority_counts"],
        "pending_remediations_count": pending_remediations,
        "compliance_percentage": compliance["overall_compliance_percentage"],
        "compliance_assessed_controls": compliance["assessed_controls"],
        "compliance_total_controls": compliance["total_controls"],
        "latest_scan": (
            {
                "id": latest_scan.id,
                "scan_name": latest_scan.scan_name,
                "scan_type": latest_scan.scan_type,
                "scan_source": latest_scan.scan_source,
                "scan_status": latest_scan.scan_status,
                "started_at": _as_utc(latest_scan.started_at),
                "completed_at": (
                    _as_utc(latest_scan.completed_at)
                    if latest_scan.completed_at
                    else None
                ),
                "total_resources": latest_scan.total_resources,
                "total_findings": latest_scan.total_findings,
            }
            if latest_scan
            else None
        ),
        "alert_summary": alerts_data["summary"],
        "historical_trends": _build_historical_trends(db),
        "system_telemetry": {
            "api_status": "healthy" if db_ok else "degraded",
            "database_connected": db_ok,
            "database_engine": "SQLite + SQLAlchemy ORM",
            "alembic_revision": _read_alembic_revision(db),
            "rules_registered": len(get_all_rules()),
            "environment_mode": settings.ENVIRONMENT_MODE,
            "cloud_connection_status": connection_status,
            "table_counts": counts,
        },
    }


def get_resource_timeline(
    db: Session,
    resource_id: int,
    *,
    include_redetected: bool = False,
) -> dict[str, Any]:
    """
    Build a chronological (newest-first) activity timeline for one simulated resource:
    config changes, finding lifecycle events, scan rule summaries, and remediations.
    """
    resource = db.query(CloudResource).filter(CloudResource.id == resource_id).first()
    if not resource:
        raise ValueError(f"Simulated cloud resource {resource_id} not found.")

    timeline: list[dict[str, Any]] = []

    # 1. Resource inventory indexing event
    timeline.append(
        {
            "event_id": f"resource-created-{resource.id}",
            "event_type": "RESOURCE_INDEXED",
            "category": "INVENTORY",
            "severity": "INFO",
            "title": f"Simulated Resource Indexed: {resource.resource_name}",
            "description": f"{resource.resource_type} in {resource.region} ({resource.environment}).",
            "actor": "Simulation Inventory",
            "details": {"resource_identifier": resource.resource_identifier, "simulated": True},
            "timestamp": _as_utc(resource.created_at),
        }
    )

    # 2. Config change & resource audit events from AuditLog
    res_audit_rows = (
        db.query(AuditLog)
        .options(joinedload(AuditLog.user))
        .filter(AuditLog.entity_type == "CLOUD_RESOURCE")
        .order_by(AuditLog.created_at.desc())
        .all()
    )
    for log in res_audit_rows:
        meta = _sanitize_metadata(_safe_json_dict(log.metadata_json))
        if (
            meta.get("resource_id") == resource.id
            or resource.resource_name in log.entity_id
            or resource.resource_name in log.description
        ):
            actor_name, _ = resolve_audit_actor(log.user, meta, default_system="System")
            timeline.append(
                {
                    "event_id": f"audit-{log.id}",
                    "event_type": log.action,
                    "category": "CONFIG_CHANGE",
                    "severity": "WARNING",
                    "title": "Simulated Configuration Updated",
                    "description": redact_sensitive_text(log.description),
                    "actor": actor_name,
                    "details": meta,
                    "timestamp": _as_utc(log.created_at),
                }
            )

    # 3. Finding detection / resolution lifecycle events
    finding_rows = (
        db.query(SecurityFinding)
        .filter(SecurityFinding.resource_id == resource.id)
        .all()
    )
    finding_ids = [f.id for f in finding_rows]
    if finding_ids:
        sfe_q = (
            db.query(ScanFindingEvent)
            .options(
                joinedload(ScanFindingEvent.finding),
                joinedload(ScanFindingEvent.scan_run),
            )
            .filter(ScanFindingEvent.finding_id.in_(finding_ids))
        )
        if not include_redetected:
            sfe_q = sfe_q.filter(ScanFindingEvent.event_type != "RE_DETECTED")
        for sfe in sfe_q.all():
            f = sfe.finding
            sc = sfe.scan_run
            timeline.append(
                {
                    "event_id": f"sfe-{sfe.id}",
                    "event_type": f"FINDING_{sfe.event_type}",
                    "category": "FINDING_LIFECYCLE",
                    "severity": "INFO" if sfe.event_type == "RESOLVED" else (f.severity if f else "MEDIUM"),
                    "title": (
                        f"{f.finding_code if f else 'Finding'} "
                        f"{sfe.event_type.replace('_', ' ').title()}"
                    ),
                    "description": (
                        f"{f.title if f else 'Rule finding'} ({f.rule_id or 'SEEDED'}) "
                        f"in scan {sc.scan_name if sc else sfe.scan_run_id}."
                    ),
                    "actor": "Assessment Engine",
                    "details": {
                        "finding_code": f.finding_code if f else None,
                        "rule_id": f.rule_id if f else None,
                        "scan_name": sc.scan_name if sc else None,
                        "event_type": sfe.event_type,
                    },
                    "timestamp": _as_utc(sfe.created_at),
                }
            )

        # 4. Remediation proposals, approvals, rejections, and simulated apply actions
        rems = (
            db.query(RemediationAction)
            .options(
                joinedload(RemediationAction.finding),
                joinedload(RemediationAction.approver),
            )
            .filter(RemediationAction.finding_id.in_(finding_ids))
            .all()
        )
        for rem in rems:
            f_code = rem.finding.finding_code if rem.finding else "N/A"
            timeline.append(
                {
                    "event_id": f"rem-proposed-{rem.id}",
                    "event_type": "REMEDIATION_PROPOSED",
                    "category": "REMEDIATION",
                    "severity": "INFO",
                    "title": f"Remediation Proposed: REM-{rem.id:03d} ({f_code})",
                    "description": rem.proposed_action,
                    "actor": "Security Operator",
                    "details": {
                        "remediation_id": f"REM-{rem.id:03d}",
                        "approval_status": rem.approval_status,
                        "execution_status": rem.execution_status,
                    },
                    "timestamp": _as_utc(rem.created_at),
                }
            )
            if rem.approved_at:
                timeline.append(
                    {
                        "event_id": f"rem-decision-{rem.id}",
                        "event_type": f"REMEDIATION_{rem.approval_status}",
                        "category": "REMEDIATION",
                        "severity": "INFO",
                        "title": f"Remediation {rem.approval_status.title()}: REM-{rem.id:03d}",
                        "description": rem.execution_result or f"Decision recorded for {f_code}.",
                        "actor": rem.approver.full_name if rem.approver else "Administrator",
                        "details": {"finding_code": f_code, "decision": rem.approval_status},
                        "timestamp": _as_utc(rem.approved_at),
                    }
                )
            if rem.executed_at:
                timeline.append(
                    {
                        "event_id": f"rem-applied-{rem.id}",
                        "event_type": "REMEDIATION_SIMULATION_APPLIED",
                        "category": "REMEDIATION",
                        "severity": "INFO",
                        "title": f"Simulated Apply Recorded: REM-{rem.id:03d}",
                        "description": rem.execution_result or f"Simulated apply for {f_code}.",
                        "actor": rem.approver.full_name if rem.approver else "Administrator",
                        "details": {"finding_code": f_code, "execution_status": rem.execution_status},
                        "timestamp": _as_utc(rem.executed_at),
                    }
                )

    # 5. Per-scan ScanRuleResult assessment summaries for this resource
    srr_rows = (
        db.query(ScanRuleResult)
        .options(joinedload(ScanRuleResult.scan_run))
        .filter(ScanRuleResult.resource_id == resource.id)
        .order_by(ScanRuleResult.assessed_at.desc())
        .all()
    )
    by_scan: dict[int, list[ScanRuleResult]] = {}
    for row in srr_rows:
        by_scan.setdefault(row.scan_run_id, []).append(row)
    for scan_run_id, rows in by_scan.items():
        scan = rows[0].scan_run
        passed = sum(1 for r in rows if r.status == "PASS")
        failed = sum(1 for r in rows if r.status == "FAIL")
        na = sum(1 for r in rows if r.status == "NOT_ASSESSED")
        timeline.append(
            {
                "event_id": f"scan-eval-{scan_run_id}-{resource.id}",
                "event_type": "ASSESSMENT_EVALUATED",
                "category": "ASSESSMENT",
                "severity": "HIGH" if failed > 0 else "INFO",
                "title": f"Assessed in {scan.scan_name if scan else f'Scan #{scan_run_id}'}",
                "description": (
                    f"Evaluated {len(rows)} rule checks on {resource.resource_name}: "
                    f"{passed} PASS, {failed} FAIL, {na} NOT_ASSESSED."
                ),
                "actor": "Assessment Engine",
                "details": {
                    "scan_name": scan.scan_name if scan else None,
                    "passed": passed,
                    "failed": failed,
                    "not_assessed": na,
                    "rules": [{"rule_id": r.rule_id, "status": r.status} for r in rows],
                },
                "timestamp": _as_utc(rows[0].assessed_at),
            }
        )

    timeline.sort(key=lambda item: (-_as_utc(item["timestamp"]).timestamp(), item["event_id"]))

    return {
        "environment_notice": MONITORING_NOTICE,
        "resource_id": resource.id,
        "resource_name": resource.resource_name,
        "resource_type": resource.resource_type,
        "security_status": resource.security_status,
        "risk_score": round(float(resource.risk_score or 0.0), 1),
        "total_events": len(timeline),
        "events": timeline,
    }
