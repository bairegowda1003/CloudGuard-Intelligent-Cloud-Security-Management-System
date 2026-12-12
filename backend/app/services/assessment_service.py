from datetime import datetime, timezone
import json
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.engine.normalizer import normalize_resource_configuration
from app.engine.rules import get_all_rules, get_rules_for_resource_type
from app.engine.types import NormalizedResource, RuleEvaluationResult
from app.models import (
    AuditLog,
    CloudAccount,
    CloudResource,
    ScanFindingEvent,
    ScanRun,
    SecurityFinding,
    User,
)


def _next_assessment_scan_name(db: Session) -> str:
    existing_count = (
        db.query(func.count(ScanRun.id))
        .filter(ScanRun.scan_source == "ASSESSMENT_ENGINE")
        .scalar()
        or 0
    )
    return f"CG-ASSESS-{existing_count + 1:03d}"


def _calculate_engine_posture_score(
    total_resources: int,
    critical: int,
    high: int,
    medium: int,
    low: int,
) -> float:
    if total_resources == 0:
        return 100.0
    penalty = critical * 9.0 + high * 4.5 + medium * 2.0 + low * 0.75
    return round(max(12.0, min(100.0, 100.0 - penalty)), 1)


def run_simulated_assessment(
    db: Session,
    *,
    current_user: User,
    resource_type: str | None = None,
    cloud_account_id: int | None = None,
) -> ScanRun:
    """
    Execute the rule-based simulated security assessment across eligible local resources.
    Creates a RUNNING ScanRun, normalizes configs, evaluates applicable rules, deduplicates
    ENGINE findings by (resource_id, rule_id), resolves remediated ENGINE findings, updates
    scan metrics, and records an AuditLog entry. Never alters SEEDED findings.
    """
    account_query = db.query(CloudAccount).filter(
        CloudAccount.provider == "LOCAL_SIMULATION"
    )
    if cloud_account_id is not None:
        account_query = account_query.filter(CloudAccount.id == cloud_account_id)
    account = account_query.order_by(CloudAccount.id.asc()).first()
    if not account:
        raise ValueError("No LOCAL_SIMULATION cloud account is available to assess.")

    now = datetime.now(timezone.utc)
    scan_type_label = (
        f"Rule Engine Assessment ({resource_type})"
        if resource_type and resource_type != "ALL"
        else "Rule Engine Full Assessment (Simulated)"
    )
    scan_run = ScanRun(
        cloud_account_id=account.id,
        scan_name=_next_assessment_scan_name(db),
        scan_type=scan_type_label,
        scan_source="ASSESSMENT_ENGINE",
        scan_status="RUNNING",
        total_resources=0,
        total_rules_evaluated=0,
        total_findings=0,
        critical_findings=0,
        high_findings=0,
        medium_findings=0,
        low_findings=0,
        new_findings_count=0,
        updated_findings_count=0,
        resolved_findings_count=0,
        not_assessed_count=0,
        started_at=now,
        completed_at=None,
    )
    db.add(scan_run)
    db.commit()
    db.refresh(scan_run)
    scan_id = scan_run.id

    try:
        res_query = db.query(CloudResource).filter(
            CloudResource.cloud_account_id == account.id
        )
        if resource_type and resource_type != "ALL":
            res_query = res_query.filter(CloudResource.resource_type == resource_type)
        resources = res_query.order_by(CloudResource.id.asc()).all()

        rules_evaluated = 0
        not_assessed_count = 0
        passed_pairs: set[tuple[int, str]] = set()
        failed_results: list[tuple[CloudResource, RuleEvaluationResult]] = []
        not_assessed_details: list[dict[str, Any]] = []
        resource_outcomes: dict[int, list[RuleEvaluationResult]] = {}
        normalized_by_res_id: dict[int, NormalizedResource] = {}

        for res in resources:
            normalized = normalize_resource_configuration(
                resource_id=res.id,
                resource_name=res.resource_name,
                resource_type=res.resource_type,
                resource_identifier=res.resource_identifier,
                region=res.region,
                environment=res.environment,
                configuration_json=res.configuration_json,
            )
            normalized_by_res_id[res.id] = normalized
            applicable_rules = get_rules_for_resource_type(res.resource_type)
            outcomes: list[RuleEvaluationResult] = []

            for rule in applicable_rules:
                rules_evaluated += 1
                result = rule.evaluator(normalized)
                outcomes.append(result)
                if result.status == "FAIL":
                    failed_results.append((res, result))
                elif result.status == "PASS":
                    passed_pairs.add((res.id, rule.rule_id))
                else:
                    not_assessed_count += 1
                    not_assessed_details.append(
                        {
                            "resource_id": res.id,
                            "resource_name": res.resource_name,
                            "rule_id": rule.rule_id,
                            "reason": result.description,
                        }
                    )

            resource_outcomes[res.id] = outcomes

        # Deduplicate ENGINE findings by (resource_id, rule_id); never mutate SEEDED findings.
        resource_ids = [r.id for r in resources]
        existing_engine_map: dict[tuple[int, str], SecurityFinding] = {}
        if resource_ids:
            existing_rows = (
                db.query(SecurityFinding)
                .filter(
                    SecurityFinding.source == "ENGINE",
                    SecurityFinding.resource_id.in_(resource_ids),
                    SecurityFinding.rule_id.isnot(None),
                )
                .all()
            )
            for row in existing_rows:
                if row.rule_id:
                    existing_engine_map[(row.resource_id, row.rule_id)] = row

        eval_time = datetime.now(timezone.utc)
        new_count = 0
        updated_count = 0
        resolved_count = 0

        sev_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
        failed_pairs: set[tuple[int, str]] = set()

        for res, result in failed_results:
            key = (res.id, result.rule_id)
            failed_pairs.add(key)
            sev_counts[result.severity] = sev_counts.get(result.severity, 0) + 1

            existing = existing_engine_map.get(key)
            if existing:
                existing.title = result.title
                existing.description = result.description
                existing.category = result.category
                existing.severity = result.severity
                existing.risk_score = result.risk_score
                existing.evidence_json = json.dumps(result.evidence)
                existing.recommendation = result.recommendation
                existing.last_detected_at = eval_time
                # Re-open only if previously RESOLVED; preserve ACCEPTED_RISK & active workflow states
                if existing.status == "RESOLVED":
                    existing.status = "OPEN"
                    existing.resolved_at = None

                updated_count += 1
                db.add(
                    ScanFindingEvent(
                        scan_run_id=scan_id,
                        finding_id=existing.id,
                        event_type="RE_DETECTED",
                        created_at=eval_time,
                    )
                )
            else:
                finding_code = f"CG-ENG-{result.rule_id}-{res.id:03d}"
                finding = SecurityFinding(
                    scan_run_id=scan_id,
                    resource_id=res.id,
                    finding_code=finding_code,
                    source="ENGINE",
                    rule_id=result.rule_id,
                    title=result.title,
                    description=result.description,
                    category=result.category,
                    severity=result.severity,
                    risk_score=result.risk_score,
                    status="OPEN",
                    evidence_json=json.dumps(result.evidence),
                    recommendation=result.recommendation,
                    detected_at=eval_time,
                    last_detected_at=eval_time,
                    resolved_at=None,
                )
                db.add(finding)
                db.flush()
                existing_engine_map[key] = finding
                new_count += 1
                db.add(
                    ScanFindingEvent(
                        scan_run_id=scan_id,
                        finding_id=finding.id,
                        event_type="DETECTED_NEW",
                        created_at=eval_time,
                    )
                )

        # Auto-resolve existing active ENGINE findings whose evaluated rule now PASSES.
        for key, existing in existing_engine_map.items():
            if key in passed_pairs and existing.status in ("OPEN", "IN_PROGRESS"):
                existing.status = "RESOLVED"
                existing.resolved_at = eval_time
                resolved_count += 1
                db.add(
                    ScanFindingEvent(
                        scan_run_id=scan_id,
                        finding_id=existing.id,
                        event_type="RESOLVED",
                        created_at=eval_time,
                    )
                )

        # Update evaluated resource security_status based on rule outcomes
        for res in resources:
            outcomes = resource_outcomes.get(res.id, [])
            norm = normalized_by_res_id[res.id]
            has_fail = any(o.status == "FAIL" for o in outcomes)
            has_pass = any(o.status == "PASS" for o in outcomes)
            if has_fail:
                res.security_status = "MISCONFIGURED"
            elif not norm.is_valid or not has_pass:
                res.security_status = "NOT_ASSESSED"
            else:
                res.security_status = "SECURE"
            res.updated_at = eval_time

        completed_at = datetime.now(timezone.utc)
        total_detected = len(failed_results)
        posture_score = _calculate_engine_posture_score(
            len(resources),
            sev_counts["CRITICAL"],
            sev_counts["HIGH"],
            sev_counts["MEDIUM"],
            sev_counts["LOW"],
        )

        scan_run.scan_status = "COMPLETED"
        scan_run.total_resources = len(resources)
        scan_run.total_rules_evaluated = rules_evaluated
        scan_run.total_findings = total_detected
        scan_run.critical_findings = sev_counts["CRITICAL"]
        scan_run.high_findings = sev_counts["HIGH"]
        scan_run.medium_findings = sev_counts["MEDIUM"]
        scan_run.low_findings = sev_counts["LOW"]
        scan_run.new_findings_count = new_count
        scan_run.updated_findings_count = updated_count
        scan_run.resolved_findings_count = resolved_count
        scan_run.not_assessed_count = not_assessed_count
        scan_run.completed_at = completed_at
        scan_run.summary_json = json.dumps(
            {
                "environment_notice": "LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION",
                "posture_score": posture_score,
                "rules_registered": len(get_all_rules()),
                "not_assessed_samples": not_assessed_details[:10],
            }
        )

        db.add(
            AuditLog(
                user_id=current_user.id,
                action="ASSESSMENT_SCAN_COMPLETED",
                entity_type="SCAN_RUN",
                entity_id=scan_run.scan_name,
                description=(
                    f"Completed simulated security assessment ({scan_run.scan_name}): "
                    f"{len(resources)} resources, {rules_evaluated} rule checks, "
                    f"{total_detected} detections ({new_count} new, {updated_count} updated, "
                    f"{resolved_count} resolved, {not_assessed_count} not assessed)."
                ),
                metadata_json=json.dumps(
                    {
                        "status": "COMPLETED",
                        "simulated": True,
                        "environment": "LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION",
                        "resources_evaluated": len(resources),
                        "rules_evaluated": rules_evaluated,
                        "findings_detected": total_detected,
                        "new_findings": new_count,
                        "updated_findings": updated_count,
                        "resolved_findings": resolved_count,
                        "not_assessed": not_assessed_count,
                    }
                ),
                created_at=completed_at,
            )
        )
        db.commit()
        db.refresh(scan_run)
        return scan_run

    except Exception as exc:
        db.rollback()
        failed_at = datetime.now(timezone.utc)
        failed_scan = db.query(ScanRun).filter(ScanRun.id == scan_id).first()
        if failed_scan:
            failed_scan.scan_status = "FAILED"
            failed_scan.error_message = str(exc)
            failed_scan.completed_at = failed_at
            db.add(
                AuditLog(
                    user_id=current_user.id,
                    action="ASSESSMENT_SCAN_FAILED",
                    entity_type="SCAN_RUN",
                    entity_id=failed_scan.scan_name,
                    description=f"Simulated security assessment failed: {exc}",
                    metadata_json=json.dumps({"status": "FAILED", "error": str(exc)}),
                    created_at=failed_at,
                )
            )
            db.commit()
        raise


def get_assessment_summary(db: Session) -> dict[str, Any]:
    latest_scan = (
        db.query(ScanRun)
        .options(joinedload(ScanRun.cloud_account))
        .filter(ScanRun.scan_source == "ASSESSMENT_ENGINE")
        .order_by(ScanRun.started_at.desc(), ScanRun.id.desc())
        .first()
    )

    engine_open_by_sev = dict(
        db.query(SecurityFinding.severity, func.count(SecurityFinding.id))
        .filter(
            SecurityFinding.source == "ENGINE",
            SecurityFinding.status.in_(("OPEN", "IN_PROGRESS")),
        )
        .group_by(SecurityFinding.severity)
        .all()
    )
    engine_open_total = sum(engine_open_by_sev.values())
    engine_resolved_total = (
        db.query(func.count(SecurityFinding.id))
        .filter(
            SecurityFinding.source == "ENGINE",
            SecurityFinding.status == "RESOLVED",
        )
        .scalar()
        or 0
    )
    seeded_total = (
        db.query(func.count(SecurityFinding.id))
        .filter(SecurityFinding.source == "SEEDED")
        .scalar()
        or 0
    )

    total_resources = db.query(func.count(CloudResource.id)).scalar() or 0
    engine_posture_score = (
        _calculate_engine_posture_score(
            latest_scan.total_resources or total_resources,
            engine_open_by_sev.get("CRITICAL", 0),
            engine_open_by_sev.get("HIGH", 0),
            engine_open_by_sev.get("MEDIUM", 0),
            engine_open_by_sev.get("LOW", 0),
        )
        if latest_scan
        else None
    )

    return {
        "has_assessment": latest_scan is not None,
        "environment_notice": "LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION",
        "latest_scan_id": latest_scan.id if latest_scan else None,
        "latest_scan_name": latest_scan.scan_name if latest_scan else None,
        "latest_status": latest_scan.scan_status if latest_scan else None,
        "last_assessed_at": (
            (latest_scan.completed_at or latest_scan.started_at)
            if latest_scan
            else None
        ),
        "resources_evaluated": latest_scan.total_resources if latest_scan else 0,
        "rules_evaluated": latest_scan.total_rules_evaluated if latest_scan else 0,
        "rules_registered": len(get_all_rules()),
        "total_detected_in_latest_scan": latest_scan.total_findings if latest_scan else 0,
        "new_findings_count": latest_scan.new_findings_count if latest_scan else 0,
        "updated_findings_count": latest_scan.updated_findings_count if latest_scan else 0,
        "resolved_findings_count": latest_scan.resolved_findings_count if latest_scan else 0,
        "not_assessed_count": latest_scan.not_assessed_count if latest_scan else 0,
        "engine_open_findings": engine_open_total,
        "engine_resolved_findings": engine_resolved_total,
        "seeded_findings_total": seeded_total,
        "severity_distribution": {
            "CRITICAL": engine_open_by_sev.get("CRITICAL", 0),
            "HIGH": engine_open_by_sev.get("HIGH", 0),
            "MEDIUM": engine_open_by_sev.get("MEDIUM", 0),
            "LOW": engine_open_by_sev.get("LOW", 0),
        },
        "engine_posture_score": engine_posture_score,
        "error_message": latest_scan.error_message if latest_scan else None,
    }
