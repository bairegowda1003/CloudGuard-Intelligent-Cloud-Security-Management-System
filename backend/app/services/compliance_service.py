from dataclasses import dataclass
from datetime import datetime
import json
from typing import Any, Literal

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.engine.normalizer import normalize_resource_configuration
from app.engine.rules import get_all_rules, get_rules_for_resource_type
from app.models import CloudResource, ScanRuleResult, ScanRun, SecurityFinding

ComplianceStatus = Literal["COMPLIANT", "NON_COMPLIANT", "NOT_ASSESSED"]

COMPLIANCE_NOTICE = "PARTIAL / SIMULATED COMPLIANCE MAPPING – LOCAL_SIMULATION ONLY"


@dataclass(frozen=True, slots=True)
class ComplianceControlDef:
    control_id: str
    framework_code: str
    domain: str
    title: str
    description: str
    severity: str
    mapped_rule_ids: tuple[str, ...]
    resource_types: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ComplianceFrameworkDef:
    code: str
    name: str
    short_name: str
    version: str
    description: str
    coverage_note: str
    controls: tuple[ComplianceControlDef, ...]


COMPLIANCE_FRAMEWORKS: tuple[ComplianceFrameworkDef, ...] = (
    ComplianceFrameworkDef(
        code="CIS_AWS",
        name="CIS AWS Foundations Benchmark",
        short_name="CIS Benchmark",
        version="Simulated Subset (v1.5 Alignment)",
        description=(
            "Evaluates simulated IAM, S3 Storage, Network Security Group, EC2 EBS, "
            "and Audit Logging configurations against selected CIS AWS Foundations controls."
        ),
        coverage_note="Partial coverage: 13 selected controls mapped across 15 simulated CloudGuard rules.",
        controls=(
            ComplianceControlDef(
                control_id="CIS-1.10",
                framework_code="CIS_AWS",
                domain="Identity & Access Management",
                title="Ensure multi-factor authentication (MFA) is enabled for all IAM users",
                description="Simulated IAM user entities must enforce MFA prior to console or privileged operations.",
                severity="HIGH",
                mapped_rule_ids=("IAM-002",),
                resource_types=("IAM_USER",),
            ),
            ComplianceControlDef(
                control_id="CIS-1.14",
                framework_code="CIS_AWS",
                domain="Identity & Access Management",
                title="Ensure access keys are rotated every 90 days or less",
                description="Simulated IAM user access keys exceeding 90 days must be rotated.",
                severity="HIGH",
                mapped_rule_ids=("IAM-004",),
                resource_types=("IAM_USER",),
            ),
            ComplianceControlDef(
                control_id="CIS-1.16",
                framework_code="CIS_AWS",
                domain="Identity & Access Management",
                title="Ensure IAM policies allowing full *:* administrative privileges are not attached",
                description="Enforce least privilege by preventing wildcard administrative policies and excessive user roles.",
                severity="CRITICAL",
                mapped_rule_ids=("IAM-001", "IAM-003"),
                resource_types=("IAM_POLICY", "IAM_USER"),
            ),
            ComplianceControlDef(
                control_id="CIS-2.1.1",
                framework_code="CIS_AWS",
                domain="Storage Security",
                title="Ensure S3 bucket server-side encryption at rest is enabled",
                description="Simulated storage buckets must enable AES256 or KMS encryption by default.",
                severity="HIGH",
                mapped_rule_ids=("STO-002",),
                resource_types=("S3_BUCKET",),
            ),
            ComplianceControlDef(
                control_id="CIS-2.1.3",
                framework_code="CIS_AWS",
                domain="Storage Security",
                title="Ensure S3 bucket object versioning is enabled",
                description="Object versioning protects against accidental deletion and unauthorized overwrites.",
                severity="LOW",
                mapped_rule_ids=("STO-003",),
                resource_types=("S3_BUCKET",),
            ),
            ComplianceControlDef(
                control_id="CIS-2.1.5",
                framework_code="CIS_AWS",
                domain="Storage Security",
                title="Ensure S3 buckets enforce Block Public Access",
                description="Prevent public bucket ACLs, open policies, and disabled Block Public Access settings.",
                severity="CRITICAL",
                mapped_rule_ids=("STO-001",),
                resource_types=("S3_BUCKET",),
            ),
            ComplianceControlDef(
                control_id="CIS-2.2.1",
                framework_code="CIS_AWS",
                domain="Compute & Data Protection",
                title="Ensure EC2 EBS volume encryption is enabled",
                description="Attached block storage volumes on simulated EC2 instances should enforce encryption.",
                severity="MEDIUM",
                mapped_rule_ids=("CMP-002",),
                resource_types=("EC2_INSTANCE",),
            ),
            ComplianceControlDef(
                control_id="CIS-3.1",
                framework_code="CIS_AWS",
                domain="Logging & Monitoring",
                title="Ensure centralized resource audit logging is enabled",
                description="Resources exposing logging telemetry flags must have audit logging enabled (marked NOT_ASSESSED if missing).",
                severity="HIGH",
                mapped_rule_ids=("LOG-001",),
                resource_types=("S3_BUCKET", "IAM_USER", "IAM_POLICY", "EC2_INSTANCE", "SECURITY_GROUP"),
            ),
            ComplianceControlDef(
                control_id="CIS-3.6",
                framework_code="CIS_AWS",
                domain="Logging & Monitoring",
                title="Ensure S3 bucket server access logging is enabled",
                description="Access logs record object-level requests made against simulated S3 buckets.",
                severity="MEDIUM",
                mapped_rule_ids=("STO-004",),
                resource_types=("S3_BUCKET",),
            ),
            ComplianceControlDef(
                control_id="CIS-5.1",
                framework_code="CIS_AWS",
                domain="Networking",
                title="Ensure security groups restrict broad public ingress port ranges",
                description="Avoid unrestricted public ranges (0.0.0.0/0 or ::/0) on broad or sensitive ports.",
                severity="HIGH",
                mapped_rule_ids=("NET-003",),
                resource_types=("SECURITY_GROUP",),
            ),
            ComplianceControlDef(
                control_id="CIS-5.2",
                framework_code="CIS_AWS",
                domain="Networking",
                title="Ensure no security groups allow ingress from 0.0.0.0/0 to SSH (port 22)",
                description="Remote SSH administration must be restricted to trusted private CIDRs or bastion paths.",
                severity="CRITICAL",
                mapped_rule_ids=("NET-001",),
                resource_types=("SECURITY_GROUP",),
            ),
            ComplianceControlDef(
                control_id="CIS-5.3",
                framework_code="CIS_AWS",
                domain="Networking",
                title="Ensure no security groups allow ingress from 0.0.0.0/0 to RDP (port 3389)",
                description="Remote RDP administration must never be exposed directly to the public internet.",
                severity="CRITICAL",
                mapped_rule_ids=("NET-002",),
                resource_types=("SECURITY_GROUP",),
            ),
        ),
    ),
    ComplianceFrameworkDef(
        code="AWS_FSBP",
        name="AWS Foundational Security Best Practices",
        short_name="AWS FSBP",
        version="Simulated Subset",
        description=(
            "Evaluates simulated cloud infrastructure against selected AWS Foundational Security "
            "Best Practices controls for IAM, S3, EC2, Security Groups, and Logging."
        ),
        coverage_note="Partial coverage: 13 selected controls mapped across 15 simulated CloudGuard rules.",
        controls=(
            ComplianceControlDef(
                control_id="FSBP-IAM.1",
                framework_code="AWS_FSBP",
                domain="IAM",
                title="IAM policies should not allow full * administrative privileges",
                description="Customer-managed IAM policies must not permit '*:*' actions across all resources.",
                severity="CRITICAL",
                mapped_rule_ids=("IAM-001",),
                resource_types=("IAM_POLICY",),
            ),
            ComplianceControlDef(
                control_id="FSBP-IAM.3",
                framework_code="AWS_FSBP",
                domain="IAM",
                title="IAM users' access keys should be rotated within 90 days",
                description="Rotate long-lived simulated IAM access credentials at or under 90-day intervals.",
                severity="HIGH",
                mapped_rule_ids=("IAM-004",),
                resource_types=("IAM_USER",),
            ),
            ComplianceControlDef(
                control_id="FSBP-IAM.5",
                framework_code="AWS_FSBP",
                domain="IAM",
                title="MFA should be enabled for all IAM users",
                description="Require multi-factor authentication on simulated IAM user identities.",
                severity="HIGH",
                mapped_rule_ids=("IAM-002",),
                resource_types=("IAM_USER",),
            ),
            ComplianceControlDef(
                control_id="FSBP-IAM.21",
                framework_code="AWS_FSBP",
                domain="IAM",
                title="IAM users should follow least-privilege policy boundaries",
                description="Avoid attaching broad full-access or AdministratorAccess privileges directly to IAM users.",
                severity="HIGH",
                mapped_rule_ids=("IAM-003",),
                resource_types=("IAM_USER",),
            ),
            ComplianceControlDef(
                control_id="FSBP-S3.2",
                framework_code="AWS_FSBP",
                domain="S3",
                title="S3 buckets should prohibit public read and write access",
                description="Block Public Access settings, private ACLs, and scoped policies prevent public data exposure.",
                severity="CRITICAL",
                mapped_rule_ids=("STO-001",),
                resource_types=("S3_BUCKET",),
            ),
            ComplianceControlDef(
                control_id="FSBP-S3.4",
                framework_code="AWS_FSBP",
                domain="S3",
                title="S3 buckets should have server-side encryption enabled",
                description="Protect simulated S3 object data at rest using AES256 or AWS_KMS encryption.",
                severity="HIGH",
                mapped_rule_ids=("STO-002",),
                resource_types=("S3_BUCKET",),
            ),
            ComplianceControlDef(
                control_id="FSBP-S3.9",
                framework_code="AWS_FSBP",
                domain="S3",
                title="S3 bucket server access logging should be enabled",
                description="Enable server access logging telemetry on simulated S3 buckets.",
                severity="MEDIUM",
                mapped_rule_ids=("STO-004",),
                resource_types=("S3_BUCKET",),
            ),
            ComplianceControlDef(
                control_id="FSBP-S3.14",
                framework_code="AWS_FSBP",
                domain="S3",
                title="S3 buckets should have versioning enabled",
                description="Maintain object version history for resilience and rollback.",
                severity="LOW",
                mapped_rule_ids=("STO-003",),
                resource_types=("S3_BUCKET",),
            ),
            ComplianceControlDef(
                control_id="FSBP-EC2.7",
                framework_code="AWS_FSBP",
                domain="EC2",
                title="EBS default/instance volumes should be encrypted",
                description="Ensure simulated EC2 instances store data on encrypted EBS volumes.",
                severity="MEDIUM",
                mapped_rule_ids=("CMP-002",),
                resource_types=("EC2_INSTANCE",),
            ),
            ComplianceControlDef(
                control_id="FSBP-EC2.8",
                framework_code="AWS_FSBP",
                domain="EC2",
                title="EC2 instances should enforce Instance Metadata Service v2 (IMDSv2)",
                description="Mitigate SSRF credential harvesting by requiring IMDSv2 session tokens.",
                severity="MEDIUM",
                mapped_rule_ids=("CMP-001",),
                resource_types=("EC2_INSTANCE",),
            ),
            ComplianceControlDef(
                control_id="FSBP-EC2.19",
                framework_code="AWS_FSBP",
                domain="Network",
                title="Security groups should restrict ingress to high-risk ports (SSH, RDP, broad ranges)",
                description="Disallow unrestricted 0.0.0.0/0 or ::/0 ingress to ports 22, 3389, or broad port ranges.",
                severity="CRITICAL",
                mapped_rule_ids=("NET-001", "NET-002", "NET-003"),
                resource_types=("SECURITY_GROUP",),
            ),
            ComplianceControlDef(
                control_id="FSBP-EC2.10",
                framework_code="AWS_FSBP",
                domain="EC2 & Telemetry",
                title="EC2 detailed monitoring telemetry should be enabled",
                description="Tracks detailed monitoring readiness on simulated EC2 compute instances.",
                severity="LOW",
                mapped_rule_ids=("CMP-003",),
                resource_types=("EC2_INSTANCE",),
            ),
            ComplianceControlDef(
                control_id="FSBP-CT.1",
                framework_code="AWS_FSBP",
                domain="Logging & Auditing",
                title="Resources should enable centralized CloudTrail / audit logging",
                description="Tracks centralized audit logging readiness across simulated resources; missing attributes stay NOT_ASSESSED.",
                severity="HIGH",
                mapped_rule_ids=("LOG-001",),
                resource_types=("S3_BUCKET", "IAM_USER", "IAM_POLICY", "EC2_INSTANCE", "SECURITY_GROUP"),
            ),
        ),
    ),
    ComplianceFrameworkDef(
        code="NIST_CSF",
        name="NIST Cybersecurity Framework",
        short_name="NIST CSF",
        version="Simulated Subset (v1.1 Categories)",
        description=(
            "Maps simulated cloud posture checks to core NIST CSF Protect and Detect "
            "subcategories across identity, data security, hardening, and monitoring."
        ),
        coverage_note="Partial coverage: 10 selected subcategories mapped across 15 simulated CloudGuard rules.",
        controls=(
            ComplianceControlDef(
                control_id="NIST-PR.AC-1",
                framework_code="NIST_CSF",
                domain="Protect – Identity & Access",
                title="Identities and credentials are issued, managed, verified, and audited",
                description="Rotate long-lived IAM credentials within 90 days to reduce stale key exposure.",
                severity="HIGH",
                mapped_rule_ids=("IAM-004",),
                resource_types=("IAM_USER",),
            ),
            ComplianceControlDef(
                control_id="NIST-PR.AC-4",
                framework_code="NIST_CSF",
                domain="Protect – Identity & Access",
                title="Access permissions and authorizations are managed via least privilege",
                description="Prevent wildcard administrative IAM policies and over-privileged user assignments.",
                severity="CRITICAL",
                mapped_rule_ids=("IAM-001", "IAM-003"),
                resource_types=("IAM_POLICY", "IAM_USER"),
            ),
            ComplianceControlDef(
                control_id="NIST-PR.AC-5",
                framework_code="NIST_CSF",
                domain="Protect – Network Integrity",
                title="Network integrity is protected through ingress boundary segregation",
                description="Block unrestricted public ingress to administrative and wide network ports.",
                severity="CRITICAL",
                mapped_rule_ids=("NET-001", "NET-002", "NET-003"),
                resource_types=("SECURITY_GROUP",),
            ),
            ComplianceControlDef(
                control_id="NIST-PR.AC-7",
                framework_code="NIST_CSF",
                domain="Protect – Identity & Access",
                title="Users and assets are authenticated commensurate with transaction risk (MFA)",
                description="Enforce Multi-Factor Authentication on simulated IAM user accounts.",
                severity="HIGH",
                mapped_rule_ids=("IAM-002",),
                resource_types=("IAM_USER",),
            ),
            ComplianceControlDef(
                control_id="NIST-PR.DS-1",
                framework_code="NIST_CSF",
                domain="Protect – Data Security",
                title="Data-at-rest is protected with cryptographic controls",
                description="Enforce server-side encryption on S3 buckets and EBS storage encryption on EC2 instances.",
                severity="HIGH",
                mapped_rule_ids=("STO-002", "CMP-002"),
                resource_types=("S3_BUCKET", "EC2_INSTANCE"),
            ),
            ComplianceControlDef(
                control_id="NIST-PR.DS-5",
                framework_code="NIST_CSF",
                domain="Protect – Data Security",
                title="Protections against data leaks are implemented",
                description="Enforce Block Public Access and private ACLs on simulated storage buckets.",
                severity="CRITICAL",
                mapped_rule_ids=("STO-001",),
                resource_types=("S3_BUCKET",),
            ),
            ComplianceControlDef(
                control_id="NIST-PR.IP-1",
                framework_code="NIST_CSF",
                domain="Protect – Baseline Hardening",
                title="Baseline configuration & recovery versioning of IT systems is maintained",
                description="Enforce IMDSv2 session hardening on EC2 and object versioning on S3 buckets.",
                severity="MEDIUM",
                mapped_rule_ids=("CMP-001", "STO-003"),
                resource_types=("EC2_INSTANCE", "S3_BUCKET"),
            ),
            ComplianceControlDef(
                control_id="NIST-PR.PT-1",
                framework_code="NIST_CSF",
                domain="Protect – Audit Records",
                title="Audit/log records are determined, documented, and implemented",
                description="Ensure centralized audit logging attributes are configured (remains NOT_ASSESSED if missing).",
                severity="HIGH",
                mapped_rule_ids=("LOG-001",),
                resource_types=("S3_BUCKET", "IAM_USER", "IAM_POLICY", "EC2_INSTANCE", "SECURITY_GROUP"),
            ),
            ComplianceControlDef(
                control_id="NIST-DE.AE-3",
                framework_code="NIST_CSF",
                domain="Detect – Event Collection",
                title="Storage access event telemetry is collected and correlated",
                description="Enable S3 bucket server access logging to capture object access trails.",
                severity="MEDIUM",
                mapped_rule_ids=("STO-004",),
                resource_types=("S3_BUCKET",),
            ),
            ComplianceControlDef(
                control_id="NIST-DE.CM-1",
                framework_code="NIST_CSF",
                domain="Detect – Continuous Monitoring",
                title="Compute infrastructure is continuously monitored for anomalous events",
                description="Enable detailed 1-minute monitoring telemetry on simulated EC2 instances.",
                severity="LOW",
                mapped_rule_ids=("CMP-003",),
                resource_types=("EC2_INSTANCE",),
            ),
        ),
    ),
)

_FRAMEWORKS_BY_CODE: dict[str, ComplianceFrameworkDef] = {
    fw.code: fw for fw in COMPLIANCE_FRAMEWORKS
}


def _safe_json_loads(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def _get_rule_title_map() -> dict[str, str]:
    return {r.rule_id: r.rule_name for r in get_all_rules()}


def _resolve_target_scan_and_checks(
    db: Session,
    scan_id: int | None = None,
) -> tuple[ScanRun | None, bool, str, list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Resolve the persisted per-rule evaluation dataset for an assessment scan.
    Strictly ignores SEEDED findings and never fabricates results.
    Returns:
      (target_scan, has_persisted_results, data_mode, check_rows, available_scans)
    """
    engine_scans = (
        db.query(ScanRun)
        .filter(
            ScanRun.scan_source == "ASSESSMENT_ENGINE",
            ScanRun.scan_status == "COMPLETED",
        )
        .order_by(ScanRun.started_at.desc(), ScanRun.id.desc())
        .all()
    )

    counts_by_scan = dict(
        db.query(ScanRuleResult.scan_run_id, func.count(ScanRuleResult.id))
        .group_by(ScanRuleResult.scan_run_id)
        .all()
    )

    available_scans = [
        {
            "id": s.id,
            "scan_name": s.scan_name,
            "started_at": s.started_at,
            "completed_at": s.completed_at,
            "has_persisted_results": counts_by_scan.get(s.id, 0) > 0,
            "persisted_checks_count": counts_by_scan.get(s.id, 0),
        }
        for s in engine_scans
    ]

    target_scan: ScanRun | None = None
    if scan_id is not None:
        target_scan = (
            db.query(ScanRun)
            .filter(ScanRun.id == scan_id, ScanRun.scan_source == "ASSESSMENT_ENGINE")
            .first()
        )
        if not target_scan:
            raise ValueError(f"Assessment scan {scan_id} not found.")
    else:
        for s in engine_scans:
            if counts_by_scan.get(s.id, 0) > 0:
                target_scan = s
                break
        if target_scan is None and engine_scans:
            target_scan = engine_scans[0]

    # Lookup ENGINE findings ONLY (SEEDED findings are strictly excluded)
    engine_findings = (
        db.query(SecurityFinding)
        .filter(
            SecurityFinding.source == "ENGINE",
            SecurityFinding.rule_id.isnot(None),
        )
        .all()
    )
    finding_by_pair: dict[tuple[int, str], SecurityFinding] = {
        (f.resource_id, f.rule_id): f for f in engine_findings if f.rule_id
    }

    checks: list[dict[str, Any]] = []
    if target_scan is not None and counts_by_scan.get(target_scan.id, 0) > 0:
        rows = (
            db.query(ScanRuleResult)
            .options(joinedload(ScanRuleResult.resource))
            .filter(ScanRuleResult.scan_run_id == target_scan.id)
            .order_by(ScanRuleResult.resource_id.asc(), ScanRuleResult.rule_id.asc())
            .all()
        )
        for row in rows:
            linked_finding = finding_by_pair.get((row.resource_id, row.rule_id))
            checks.append(
                {
                    "resource_id": row.resource_id,
                    "resource_name": row.resource.resource_name if row.resource else f"Resource #{row.resource_id}",
                    "resource_type": row.resource_type,
                    "region": row.resource.region if row.resource else "unknown",
                    "environment": row.resource.environment if row.resource else "Simulation",
                    "rule_id": row.rule_id,
                    "category": row.category,
                    "severity": row.severity,
                    "status": row.status,
                    "title": row.title,
                    "description": row.description,
                    "evidence": _safe_json_loads(row.evidence_json),
                    "assessed_at": row.assessed_at,
                    "finding_code": linked_finding.finding_code if linked_finding else None,
                    "finding_status": linked_finding.status if linked_finding else None,
                    "finding_priority": linked_finding.priority if linked_finding else None,
                }
            )
        return target_scan, True, "PERSISTED_SCAN_RESULTS", checks, available_scans

    # Pre-P6 scan without persisted ScanRuleResult rows, or no engine scan run yet:
    # Read-only evaluation against CloudResource configs keeps historical data honest
    # while explicitly marking has_persisted_results=False.
    resources = db.query(CloudResource).order_by(CloudResource.id.asc()).all()
    if target_scan is None:
        return None, False, "NO_ASSESSMENT_RUN", [], available_scans

    for res in resources:
        norm = normalize_resource_configuration(
            resource_id=res.id,
            resource_name=res.resource_name,
            resource_type=res.resource_type,
            resource_identifier=res.resource_identifier,
            region=res.region,
            environment=res.environment,
            configuration_json=res.configuration_json,
        )
        for rule in get_rules_for_resource_type(res.resource_type):
            ev = rule.evaluator(norm)
            linked_finding = finding_by_pair.get((res.id, rule.rule_id))
            checks.append(
                {
                    "resource_id": res.id,
                    "resource_name": res.resource_name,
                    "resource_type": res.resource_type,
                    "region": res.region,
                    "environment": res.environment,
                    "rule_id": rule.rule_id,
                    "category": ev.category,
                    "severity": ev.severity,
                    "status": ev.status,
                    "title": ev.title,
                    "description": ev.description,
                    "evidence": ev.evidence,
                    "assessed_at": target_scan.completed_at or target_scan.started_at,
                    "finding_code": linked_finding.finding_code if linked_finding else None,
                    "finding_status": linked_finding.status if linked_finding else None,
                    "finding_priority": linked_finding.priority if linked_finding else None,
                }
            )
    return target_scan, False, "DRY_RUN_FALLBACK", checks, available_scans


def _evaluate_control(
    control: ComplianceControlDef,
    checks_by_rule: dict[str, list[dict[str, Any]]],
    rule_titles: dict[str, str],
) -> dict[str, Any]:
    matched_checks: list[dict[str, Any]] = []
    for rid in control.mapped_rule_ids:
        matched_checks.extend(checks_by_rule.get(rid, []))

    passed = sum(1 for c in matched_checks if c["status"] == "PASS")
    failed = sum(1 for c in matched_checks if c["status"] == "FAIL")
    not_assessed = sum(1 for c in matched_checks if c["status"] == "NOT_ASSESSED")
    assessed = passed + failed

    # Accurate compliance rollup:
    # - Any FAIL => NON_COMPLIANT
    # - All mapped checks assessed and passed (>0) => COMPLIANT
    # - Zero assessed checks OR unassessed rules without failures => NOT_ASSESSED (never counted as PASS)
    if failed > 0:
        status: ComplianceStatus = "NON_COMPLIANT"
    elif passed > 0 and not_assessed == 0:
        status = "COMPLIANT"
    else:
        status = "NOT_ASSESSED"

    pass_rate = round((passed / assessed) * 100.0, 1) if assessed > 0 else 0.0

    return {
        "control_id": control.control_id,
        "framework_code": control.framework_code,
        "domain": control.domain,
        "title": control.title,
        "description": control.description,
        "severity": control.severity,
        "mapped_rules": [
            {"rule_id": rid, "rule_name": rule_titles.get(rid, rid)}
            for rid in control.mapped_rule_ids
        ],
        "resource_types": list(control.resource_types),
        "status": status,
        "total_checks": len(matched_checks),
        "assessed_checks": assessed,
        "passed_checks": passed,
        "failed_checks": failed,
        "not_assessed_checks": not_assessed,
        "check_pass_rate": pass_rate,
        "resource_checks": matched_checks,
    }


def _evaluate_framework(
    fw: ComplianceFrameworkDef,
    checks_by_rule: dict[str, list[dict[str, Any]]],
    rule_titles: dict[str, str],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    controls = [
        _evaluate_control(ctrl, checks_by_rule, rule_titles) for ctrl in fw.controls
    ]
    total_controls = len(controls)
    compliant_controls = sum(1 for c in controls if c["status"] == "COMPLIANT")
    non_compliant_controls = sum(1 for c in controls if c["status"] == "NON_COMPLIANT")
    not_assessed_controls = sum(1 for c in controls if c["status"] == "NOT_ASSESSED")
    assessed_controls = compliant_controls + non_compliant_controls

    # Never count NOT_ASSESSED as PASS
    compliance_percentage = (
        round((compliant_controls / assessed_controls) * 100.0, 1)
        if assessed_controls > 0
        else 0.0
    )
    coverage_percentage = (
        round((assessed_controls / total_controls) * 100.0, 1)
        if total_controls > 0
        else 0.0
    )

    passed_checks = sum(c["passed_checks"] for c in controls)
    failed_checks = sum(c["failed_checks"] for c in controls)
    not_assessed_checks = sum(c["not_assessed_checks"] for c in controls)

    summary = {
        "framework_code": fw.code,
        "framework_name": fw.name,
        "short_name": fw.short_name,
        "version": fw.version,
        "description": fw.description,
        "coverage_note": fw.coverage_note,
        "is_partial_coverage": True,
        "is_simulated": True,
        "total_controls": total_controls,
        "assessed_controls": assessed_controls,
        "compliant_controls": compliant_controls,
        "non_compliant_controls": non_compliant_controls,
        "not_assessed_controls": not_assessed_controls,
        "compliance_percentage": compliance_percentage,
        "coverage_percentage": coverage_percentage,
        "passed_checks": passed_checks,
        "failed_checks": failed_checks,
        "not_assessed_checks": not_assessed_checks,
    }
    return summary, controls


def get_compliance_overview(
    db: Session,
    *,
    scan_id: int | None = None,
) -> dict[str, Any]:
    target_scan, has_persisted, data_mode, checks, available_scans = (
        _resolve_target_scan_and_checks(db, scan_id=scan_id)
    )
    checks_by_rule: dict[str, list[dict[str, Any]]] = {}
    for c in checks:
        checks_by_rule.setdefault(c["rule_id"], []).append(c)

    rule_titles = _get_rule_title_map()
    frameworks_out: list[dict[str, Any]] = []
    all_controls: list[dict[str, Any]] = []

    for fw in COMPLIANCE_FRAMEWORKS:
        fw_summary, fw_controls = _evaluate_framework(fw, checks_by_rule, rule_titles)
        frameworks_out.append(fw_summary)
        all_controls.extend(fw_controls)

    total_controls = len(all_controls)
    compliant_controls = sum(1 for c in all_controls if c["status"] == "COMPLIANT")
    non_compliant_controls = sum(1 for c in all_controls if c["status"] == "NON_COMPLIANT")
    not_assessed_controls = sum(1 for c in all_controls if c["status"] == "NOT_ASSESSED")
    assessed_controls = compliant_controls + non_compliant_controls

    overall_compliance_pct = (
        round((compliant_controls / assessed_controls) * 100.0, 1)
        if assessed_controls > 0
        else 0.0
    )
    overall_coverage_pct = (
        round((assessed_controls / total_controls) * 100.0, 1)
        if total_controls > 0
        else 0.0
    )

    seeded_excluded_count = (
        db.query(func.count(SecurityFinding.id))
        .filter(SecurityFinding.source == "SEEDED")
        .scalar()
        or 0
    )

    return {
        "compliance_notice": COMPLIANCE_NOTICE,
        "environment_notice": "LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION",
        "is_partial_coverage": True,
        "is_simulated": True,
        "seeded_findings_excluded": seeded_excluded_count,
        "scan_id": target_scan.id if target_scan else None,
        "scan_name": target_scan.scan_name if target_scan else None,
        "assessed_at": (
            (target_scan.completed_at or target_scan.started_at)
            if target_scan
            else None
        ),
        "has_persisted_results": has_persisted,
        "data_mode": data_mode,
        "overall_compliance_percentage": overall_compliance_pct,
        "overall_coverage_percentage": overall_coverage_pct,
        "total_controls": total_controls,
        "assessed_controls": assessed_controls,
        "compliant_controls": compliant_controls,
        "non_compliant_controls": non_compliant_controls,
        "not_assessed_controls": not_assessed_controls,
        "total_rule_checks": len(checks),
        "frameworks": frameworks_out,
        "available_scans": available_scans,
    }


def get_framework_detail(
    db: Session,
    framework_code: str,
    *,
    scan_id: int | None = None,
    status_filter: str | None = None,
    resource_type: str | None = None,
    search: str | None = None,
) -> dict[str, Any]:
    fw = _FRAMEWORKS_BY_CODE.get(framework_code.upper())
    if not fw:
        raise KeyError(f"Unknown compliance framework '{framework_code}'.")

    target_scan, has_persisted, data_mode, checks, _ = _resolve_target_scan_and_checks(
        db, scan_id=scan_id
    )
    checks_by_rule: dict[str, list[dict[str, Any]]] = {}
    for c in checks:
        checks_by_rule.setdefault(c["rule_id"], []).append(c)

    rule_titles = _get_rule_title_map()
    fw_summary, controls = _evaluate_framework(fw, checks_by_rule, rule_titles)

    filtered_controls = controls
    if status_filter and status_filter != "ALL":
        filtered_controls = [
            c for c in filtered_controls if c["status"] == status_filter.upper()
        ]
    if resource_type and resource_type != "ALL":
        filtered_controls = [
            c for c in filtered_controls if resource_type.upper() in c["resource_types"]
        ]
    if search:
        q = search.strip().lower()
        filtered_controls = [
            c
            for c in filtered_controls
            if q in c["control_id"].lower()
            or q in c["title"].lower()
            or q in c["domain"].lower()
            or any(q in r["rule_id"].lower() for r in c["mapped_rules"])
            or any(q in rc["resource_name"].lower() for rc in c["resource_checks"])
        ]

    return {
        "compliance_notice": COMPLIANCE_NOTICE,
        "environment_notice": "LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION",
        "scan_id": target_scan.id if target_scan else None,
        "scan_name": target_scan.scan_name if target_scan else None,
        "assessed_at": (
            (target_scan.completed_at or target_scan.started_at)
            if target_scan
            else None
        ),
        "has_persisted_results": has_persisted,
        "data_mode": data_mode,
        "framework": fw_summary,
        "total_controls_matched": len(filtered_controls),
        "controls": filtered_controls,
    }


def get_compliance_report_payload(db: Session) -> dict[str, Any]:
    """Compile framework summaries & control rows for the Reports module & CSV/PDF export."""
    overview = get_compliance_overview(db)
    target_scan, _, _, checks, _ = _resolve_target_scan_and_checks(db)
    checks_by_rule: dict[str, list[dict[str, Any]]] = {}
    for c in checks:
        checks_by_rule.setdefault(c["rule_id"], []).append(c)
    rule_titles = _get_rule_title_map()

    control_rows: list[dict[str, Any]] = []
    for fw in COMPLIANCE_FRAMEWORKS:
        _, controls = _evaluate_framework(fw, checks_by_rule, rule_titles)
        for ctrl in controls:
            control_rows.append(
                {
                    "framework_code": fw.code,
                    "framework_name": fw.short_name,
                    "control_id": ctrl["control_id"],
                    "domain": ctrl["domain"],
                    "title": ctrl["title"],
                    "severity": ctrl["severity"],
                    "status": ctrl["status"],
                    "mapped_rules": [r["rule_id"] for r in ctrl["mapped_rules"]],
                    "assessed_checks": ctrl["assessed_checks"],
                    "passed_checks": ctrl["passed_checks"],
                    "failed_checks": ctrl["failed_checks"],
                    "not_assessed_checks": ctrl["not_assessed_checks"],
                    "check_pass_rate": ctrl["check_pass_rate"],
                }
            )

    return {
        "compliance_notice": overview["compliance_notice"],
        "scan_name": overview["scan_name"],
        "assessed_at": overview["assessed_at"],
        "has_persisted_results": overview["has_persisted_results"],
        "seeded_findings_excluded": overview["seeded_findings_excluded"],
        "overall_compliance_percentage": overview["overall_compliance_percentage"],
        "overall_coverage_percentage": overview["overall_coverage_percentage"],
        "total_controls": overview["total_controls"],
        "assessed_controls": overview["assessed_controls"],
        "compliant_controls": overview["compliant_controls"],
        "non_compliant_controls": overview["non_compliant_controls"],
        "not_assessed_controls": overview["not_assessed_controls"],
        "frameworks": overview["frameworks"],
        "controls": control_rows,
    }
