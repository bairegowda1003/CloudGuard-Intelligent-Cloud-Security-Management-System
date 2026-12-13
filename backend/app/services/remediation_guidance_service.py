from dataclasses import dataclass
from datetime import datetime, timezone
import json
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models import AuditLog, CloudResource, RemediationAction, SecurityFinding, User
from app.services.compliance_service import COMPLIANCE_FRAMEWORKS
from app.services.risk_scoring_service import PRIORITY_LABELS

SIMULATION_GUIDANCE_NOTICE = (
    "LOCAL_SIMULATION ONLY – Recommendations and remediation approvals do not "
    "modify live AWS infrastructure or automatically mark findings RESOLVED."
)


@dataclass(frozen=True, slots=True)
class RulePlaybook:
    rule_id: str
    guidance_title: str
    why_it_matters: str
    security_impact: str
    steps: tuple[str, ...]
    operational_impact: str
    expected_outcome: str
    config_keys: tuple[str, ...]
    recommended_config: dict[str, Any]
    not_assessed_if_missing: tuple[str, ...] = ()


def _safe_json_dict(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


_RULE_PLAYBOOKS: dict[str, RulePlaybook] = {
    "IAM-001": RulePlaybook(
        rule_id="IAM-001",
        guidance_title="Replace wildcard administrative IAM policy statements with scoped permissions",
        why_it_matters=(
            "Policies permitting Action '*' on Resource '*' grant unrestricted control over "
            "every service and dataset. If any attached identity is compromised, an attacker "
            "gains full account-wide administrative takeover."
        ),
        security_impact=(
            "Full administrative blast radius across storage, compute, networking, and IAM "
            "control planes."
        ),
        steps=(
            "Review attached entities using this simulated policy and identify actual required service actions.",
            "Replace wildcard actions ('*', '*:*') with explicit service actions (e.g., s3:GetObject, ec2:DescribeInstances).",
            "Scope target Resource values from '*' to specific resource identifiers or prefixes.",
            "Re-evaluate permissions in the simulated workspace after scoping policy statements.",
        ),
        operational_impact=(
            "High operational caution: tightening overly broad policies may cause permission denials "
            "for workflows relying on undocumented actions until scoped permissions are verified."
        ),
        expected_outcome=(
            "Eliminates wildcard administrative escalation path, lowers IAM policy risk index, "
            "and satisfies CIS-1.16, FSBP-IAM.1, and NIST-PR.AC-4 upon reassessment."
        ),
        config_keys=("statement_effect", "actions", "resources", "attached_entities"),
        recommended_config={
            "statement_effect": "Allow",
            "actions": ["<scoped-service-actions> (e.g. s3:GetObject, ec2:Describe*)"],
            "resources": ["<explicit-resource-identifiers> (no '*')"],
            "note": "Guidance only – Policy editor not implemented for IAM_POLICY",
        },
    ),
    "IAM-002": RulePlaybook(
        rule_id="IAM-002",
        guidance_title="Enforce Multi-Factor Authentication (MFA) for IAM user",
        why_it_matters=(
            "IAM accounts protected only by a password or single static credential can be "
            "compromised via phishing, credential stuffing, or password reuse."
        ),
        security_impact=(
            "High probability of unauthorized console or privileged session access without a second factor."
        ),
        steps=(
            "Verify whether the simulated IAM user represents an interactive human operator or service workflow.",
            "Enable virtual/hardware MFA (`mfa_enabled: true`) for interactive user login.",
            "For automated workloads that cannot complete MFA prompts, migrate to short-lived federated roles instead of static users.",
            "Require MFA context in sensitive IAM policy conditions.",
        ),
        operational_impact=(
            "Moderate: existing interactive sign-ins will require MFA token setup before next authentication."
        ),
        expected_outcome=(
            "Prevents single-factor credential compromise, improves IAM user risk index, "
            "and aligns with CIS-1.10, FSBP-IAM.5, and NIST-PR.AC-7."
        ),
        config_keys=("mfa_enabled", "attached_policies"),
        recommended_config={
            "mfa_enabled": True,
            "note": "Guidance only – Config editor currently supports S3_BUCKET only",
        },
    ),
    "IAM-003": RulePlaybook(
        rule_id="IAM-003",
        guidance_title="Remove excessive administrative permissions from IAM user",
        why_it_matters=(
            "Attaching AdministratorAccess, PowerUserAccess, or FullAccess directly to users "
            "violates least privilege and expands damage from accidental mistakes or key leaks."
        ),
        security_impact=(
            "Allows privilege abuse across unrelated cloud services and bypasses separation of duties."
        ),
        steps=(
            "Audit all policies listed in `attached_policies` / `permissions` for the simulated user.",
            "Detach broad managed administrative policies (e.g., AdministratorAccess, PowerUserAccess).",
            "Replace direct user grants with role-scoped read/write policies restricted to the user's team.",
        ),
        operational_impact=(
            "Medium to High: administrative tasks previously executed under this user will require scoped role assumption."
        ),
        expected_outcome=(
            "Enforces least-privilege access boundaries and aligns with CIS-1.16, FSBP-IAM.21, and NIST-PR.AC-4."
        ),
        config_keys=("attached_policies", "mfa_enabled"),
        recommended_config={
            "attached_policies": ["ReadOnlyAccess or ScopedWorkloadPolicy (least privilege)"],
            "note": "Guidance only – Config editor currently supports S3_BUCKET only",
        },
    ),
    "IAM-004": RulePlaybook(
        rule_id="IAM-004",
        guidance_title="Rotate IAM access keys older than 90 days",
        why_it_matters=(
            "Long-lived static access keys increase the window during which undetected leaked "
            "credentials from logs, source code, or developer workstations can be exploited."
        ),
        security_impact=(
            "Prolonged exposure to silent API abuse using stale static credentials."
        ),
        steps=(
            "Check `access_key_age_days` and locate integrations using the aged credential.",
            "Issue a replacement access key or migrate the workload to temporary STS role tokens.",
            "Update application configuration with the rotated key and verify connectivity.",
            "Deactivate and delete the legacy access key (>90 days old).",
        ),
        operational_impact=(
            "Medium: workloads using the old key will lose API access if retired before updating secrets."
        ),
        expected_outcome=(
            "Reduces credential longevity below 90 days and aligns with CIS-1.14, FSBP-IAM.3, and NIST-PR.AC-1."
        ),
        config_keys=("access_key_age_days", "attached_policies"),
        recommended_config={
            "access_key_age_days": "<= 90 (or retire static keys in favor of STS)",
            "note": "Guidance only – Config editor currently supports S3_BUCKET only",
        },
    ),
    "STO-001": RulePlaybook(
        rule_id="STO-001",
        guidance_title="Enable S3 Block Public Access and enforce private bucket ACL",
        why_it_matters=(
            "Publicly accessible storage buckets expose sensitive exports, backups, or customer data "
            "directly to unauthenticated internet scanning and automated exfiltration."
        ),
        security_impact=(
            "Critical data breach and unauthorized public read/write exposure across internet sources."
        ),
        steps=(
            "Open Cloud Resources -> Inspect the S3 bucket -> click Edit Configuration.",
            "Set `public_access_block` to `Enabled` (`true`).",
            "Change `acl` from `public-read` to `private` and remove any wildcard public bucket policy.",
            "Save changes and run a new Security Assessment in Scan History or Dashboard to resolve STO-001.",
        ),
        operational_impact=(
            "Low for internal buckets; verify no legitimate public web asset depends on unauthenticated S3 reads before restricting."
        ),
        expected_outcome=(
            "Eliminates public data exposure (P1), drops resource risk score sharply, "
            "and makes CIS-2.1.5, FSBP-S3.2, and NIST-PR.DS-5 COMPLIANT after reassessment."
        ),
        config_keys=("public_access_block", "acl"),
        recommended_config={
            "public_access_block": True,
            "acl": "private",
        },
    ),
    "STO-002": RulePlaybook(
        rule_id="STO-002",
        guidance_title="Enable default server-side encryption (SSE-AES256 or SSE-KMS) on S3 bucket",
        why_it_matters=(
            "Unencrypted storage buckets fail baseline data-protection requirements and leave "
            "stored objects unprotected against unauthorized underlying storage inspection."
        ),
        security_impact=(
            "Sensitive stored data lacks cryptographic protection at rest and fails encryption compliance controls."
        ),
        steps=(
            "Open Cloud Resources -> Inspect the S3 bucket -> click Edit Configuration.",
            "Change `encryption` from `NONE` to `AWS_KMS` (preferred for key audit control) or `AES256`.",
            "Save changes in local simulation.",
            "Run a new Security Assessment to verify STO-002 resolves cleanly.",
        ),
        operational_impact=(
            "Negligible operational disruption for standard SSE-AES256; KMS policies must allow workload roles if using AWS_KMS."
        ),
        expected_outcome=(
            "Protects bucket objects at rest, reduces S3 resource risk score, "
            "and satisfies CIS-2.1.1, FSBP-S3.4, and NIST-PR.DS-1 after reassessment."
        ),
        config_keys=("encryption",),
        recommended_config={
            "encryption": "AWS_KMS (or AES256)",
        },
    ),
    "STO-003": RulePlaybook(
        rule_id="STO-003",
        guidance_title="Enable S3 bucket object versioning",
        why_it_matters=(
            "Without object versioning, accidental deletions, buggy overwrites, or ransomware-style "
            "object modifications permanently destroy prior object states."
        ),
        security_impact=(
            "Reduced resilience against accidental or malicious object tampering and overwrite loss."
        ),
        steps=(
            "Open Cloud Resources -> Inspect the S3 bucket -> click Edit Configuration.",
            "Change `versioning` from `Suspended` to `Enabled`.",
            "Save changes and trigger a new Security Assessment.",
        ),
        operational_impact=(
            "Low impact; note that retaining multiple historical object versions increases simulated storage consumption unless lifecycle expiration is paired."
        ),
        expected_outcome=(
            "Improves object recovery posture and aligns with CIS-2.1.3, FSBP-S3.14, and NIST-PR.IP-1."
        ),
        config_keys=("versioning",),
        recommended_config={
            "versioning": "Enabled",
        },
    ),
    "STO-004": RulePlaybook(
        rule_id="STO-004",
        guidance_title="Enable S3 bucket server access logging",
        why_it_matters=(
            "Without server access logging, security teams cannot reconstruct who accessed, "
            "downloaded, or modified bucket objects during a security investigation."
        ),
        security_impact=(
            "Forensic blind spot during suspected S3 data exfiltration or unauthorized object access."
        ),
        steps=(
            "Open Cloud Resources -> Inspect the S3 bucket -> click Edit Configuration.",
            "Set `server_access_logging` to `Enabled` (`true`).",
            "Ensure logs target a dedicated central audit log bucket.",
            "Save changes and run a new Security Assessment.",
        ),
        operational_impact=(
            "Minimal runtime impact; adds log delivery records for audit retention."
        ),
        expected_outcome=(
            "Restores storage audit visibility and satisfies CIS-3.6, FSBP-S3.9, and NIST-DE.AE-3 after reassessment."
        ),
        config_keys=("server_access_logging",),
        recommended_config={
            "server_access_logging": True,
        },
    ),
    "NET-001": RulePlaybook(
        rule_id="NET-001",
        guidance_title="Revoke unrestricted public SSH ingress (TCP port 22 from 0.0.0.0/0 or ::/0)",
        why_it_matters=(
            "Exposing SSH port 22 to the entire internet invites continuous automated brute-force "
            "attacks, credential stuffing, and zero-day OpenSSH exploitation."
        ),
        security_impact=(
            "Direct external entry point for remote shell compromise and lateral VPC pivot."
        ),
        steps=(
            "Inspect `ingress_rules` on the simulated Security Group and locate rules allowing port 22 from 0.0.0.0/0 or ::/0.",
            "Remove public 0.0.0.0/0 and ::/0 SSH entries.",
            "Restrict SSH exclusively to trusted VPN/bastion private CIDRs (e.g., 10.20.0.0/16) or replace SSH with SSM Session Manager.",
        ),
        operational_impact=(
            "High caution: administrators currently connecting from ad-hoc public IPs must use VPN or bastion access once restricted."
        ),
        expected_outcome=(
            "Eliminates critical public SSH exposure (P1) and aligns with CIS-5.2, FSBP-EC2.19, and NIST-PR.AC-5."
        ),
        config_keys=("ingress_rules", "vpc_id"),
        recommended_config={
            "ingress_rules": "Restrict port 22 to private corporate/bastion CIDR (no 0.0.0.0/0 or ::/0)",
            "note": "Guidance only – Config editor currently supports S3_BUCKET only",
        },
    ),
    "NET-002": RulePlaybook(
        rule_id="NET-002",
        guidance_title="Revoke unrestricted public RDP ingress (TCP port 3389 from 0.0.0.0/0 or ::/0)",
        why_it_matters=(
            "Publicly exposed RDP is one of the primary initial-access vectors used by ransomware "
            "operators and automated brute-force botnets."
        ),
        security_impact=(
            "Critical remote desktop exposure leading to host takeover and network propagation."
        ),
        steps=(
            "Inspect `ingress_rules` for rules permitting port 3389 from 0.0.0.0/0 or ::/0.",
            "Revoke public internet RDP rules immediately.",
            "Allow RDP only over encrypted VPN tunnels or private corporate IP ranges.",
        ),
        operational_impact=(
            "High caution: remote Windows administration will require VPN or private jump-host connectivity."
        ),
        expected_outcome=(
            "Closes critical public RDP exposure (P1) and aligns with CIS-5.3, FSBP-EC2.19, and NIST-PR.AC-5."
        ),
        config_keys=("ingress_rules", "vpc_id"),
        recommended_config={
            "ingress_rules": "Restrict port 3389 to private corporate CIDR (no 0.0.0.0/0 or ::/0)",
            "note": "Guidance only – Config editor currently supports S3_BUCKET only",
        },
    ),
    "NET-003": RulePlaybook(
        rule_id="NET-003",
        guidance_title="Restrict broad public port ranges and database ports to internal VPC CIDRs",
        why_it_matters=(
            "Wide port ranges (e.g., 8000–9090) and database ports (e.g., PostgreSQL 5432, MySQL 3306) "
            "open to 0.0.0.0/0 drastically expand the external attack surface."
        ),
        security_impact=(
            "Exposes internal application listeners and database services directly to internet scanners."
        ),
        steps=(
            "Review `ingress_rules` for multi-port ranges (`span >= 10`) or sensitive database ports exposed publicly.",
            "Break broad ranges into individual explicitly required service ports (e.g., HTTPS 443 via ALB).",
            "Restrict database and internal microservice ports exclusively to internal VPC CIDR blocks (RFC-1918).",
        ),
        operational_impact=(
            "Medium: services relying on arbitrary ephemeral ports across public IPs must move behind an internal subnet or load balancer."
        ),
        expected_outcome=(
            "Shrinks external network attack surface and aligns with CIS-5.1, FSBP-EC2.19, and NIST-PR.AC-5."
        ),
        config_keys=("ingress_rules", "vpc_id"),
        recommended_config={
            "ingress_rules": "Replace wide/database 0.0.0.0/0 rules with specific VPC-internal CIDRs (e.g., 10.20.0.0/16)",
            "note": "Guidance only – Config editor currently supports S3_BUCKET only",
        },
    ),
    "CMP-001": RulePlaybook(
        rule_id="CMP-001",
        guidance_title="Require IMDSv2 session tokens on EC2 instance metadata",
        why_it_matters=(
            "IMDSv1 uses unauthenticated HTTP GET requests that can be abused via SSRF vulnerabilities "
            "in web gateways or proxies to steal attached instance IAM role credentials."
        ),
        security_impact=(
            "SSRF bugs on public-facing compute instances can escalate into AWS/cloud credential theft."
        ),
        steps=(
            "Check `imdsv2_required` status on the simulated EC2 instance.",
            "Update instance metadata options to require session-oriented tokens (`HttpTokens = required` / `imdsv2_required: true`).",
            "Verify hosted applications support AWS SDK v2/IMDSv2 token headers before enforcement.",
        ),
        operational_impact=(
            "Low to Medium: very old SDKs or custom curl scripts calling http://169.254.169.254 without a PUT session token will fail until updated."
        ),
        expected_outcome=(
            "Mitigates SSRF metadata credential harvesting and satisfies FSBP-EC2.8 and NIST-PR.IP-1."
        ),
        config_keys=("imdsv2_required", "public_ip", "instance_type"),
        recommended_config={
            "imdsv2_required": True,
            "note": "Guidance only – Config editor currently supports S3_BUCKET only",
        },
    ),
    "CMP-002": RulePlaybook(
        rule_id="CMP-002",
        guidance_title="Enable encryption at rest for attached EC2 EBS volumes",
        why_it_matters=(
            "Unencrypted EBS volumes expose OS disks, temporary data files, and cached secrets if "
            "snapshots are copied or storage media is mishandled."
        ),
        security_impact=(
            "Sensitive compute data and snapshots remain readable without KMS key authorization."
        ),
        steps=(
            "Verify `ebs_encrypted` status and inventory unencrypted volumes attached to the instance.",
            "Enable account-level EBS encryption by default for newly provisioned volumes.",
            "Create an encrypted snapshot copy of unencrypted volumes, provision encrypted volumes, and swap during a maintenance window.",
        ),
        operational_impact=(
            "Medium: migrating an existing root or data volume requires a planned snapshot/swap maintenance window."
        ),
        expected_outcome=(
            "Protects persistent block storage at rest and aligns with CIS-2.2.1, FSBP-EC2.7, and NIST-PR.DS-1."
        ),
        config_keys=("ebs_encrypted", "instance_type"),
        recommended_config={
            "ebs_encrypted": True,
            "note": "Guidance only – Config editor currently supports S3_BUCKET only",
        },
    ),
    "CMP-003": RulePlaybook(
        rule_id="CMP-003",
        guidance_title="Enable detailed 1-minute CloudWatch monitoring telemetry on EC2",
        why_it_matters=(
            "Standard 5-minute metric intervals delay anomaly detection during crypto-mining spikes, "
            "traffic floods, or CPU exhaustion incidents."
        ),
        security_impact=(
            "Slower incident detection for resource abuse and availability anomalies."
        ),
        steps=(
            "Inspect `detailed_monitoring` on the simulated EC2 instance.",
            "Enable 1-minute detailed monitoring (`detailed_monitoring: true`) for production or internet-facing compute nodes.",
        ),
        operational_impact=(
            "Negligible technical risk; introduces minor additional CloudWatch metric ingestion volume."
        ),
        expected_outcome=(
            "Improves compute telemetry granularity and aligns with FSBP-EC2.10 and NIST-DE.CM-1."
        ),
        config_keys=("detailed_monitoring", "instance_type"),
        recommended_config={
            "detailed_monitoring": True,
            "note": "Guidance only – Config editor currently supports S3_BUCKET only",
        },
        not_assessed_if_missing=("detailed_monitoring",),
    ),
    "LOG-001": RulePlaybook(
        rule_id="LOG-001",
        guidance_title="Configure and expose centralized resource audit logging telemetry",
        why_it_matters=(
            "Without centralized CloudTrail, VPC Flow Logs, or resource audit logging, security teams "
            "cannot detect unauthorized API activity or prove compliance coverage."
        ),
        security_impact=(
            "Account-wide detection gap; audit logging controls remain NOT_ASSESSED until telemetry configuration is recorded."
        ),
        steps=(
            "Verify whether the resource configuration exposes an explicit `audit_logging_enabled` flag.",
            "Enable centralized audit logging (CloudTrail / VPC Flow Logs / S3 Audit Trails) across production accounts.",
            "Record the explicit `audit_logging_enabled: true` attribute in resource configuration metadata to transition LOG-001 from NOT_ASSESSED to ASSESSED.",
        ),
        operational_impact=(
            "Minimal service impact; requires log storage destination and retention policy."
        ),
        expected_outcome=(
            "Eliminates compliance blind spots for CIS-3.1, FSBP-CT.1, and NIST-PR.PT-1."
        ),
        config_keys=("audit_logging_enabled",),
        recommended_config={
            "audit_logging_enabled": True,
            "note": "Currently Not Assessed where audit_logging_enabled is absent",
        },
        not_assessed_if_missing=("audit_logging_enabled",),
    ),
}


def get_related_compliance_controls(rule_id: str | None) -> list[dict[str, str]]:
    if not rule_id:
        return []
    controls: list[dict[str, str]] = []
    for fw in COMPLIANCE_FRAMEWORKS:
        for ctrl in fw.controls:
            if rule_id in ctrl.mapped_rule_ids:
                controls.append(
                    {
                        "framework_code": fw.code,
                        "framework_name": fw.short_name,
                        "control_id": ctrl.control_id,
                        "title": ctrl.title,
                    }
                )
    return controls


def _extract_current_configuration(
    raw_config: dict[str, Any],
    playbook: RulePlaybook | None,
) -> dict[str, Any]:
    if not raw_config:
        return {"status": "Not Available (no persisted configuration metadata)"}
    if not playbook:
        return dict(raw_config)

    snapshot: dict[str, Any] = {}
    for key in playbook.config_keys:
        if key in raw_config and raw_config[key] is not None:
            snapshot[key] = raw_config[key]
        elif key in playbook.not_assessed_if_missing:
            snapshot[key] = "Not Assessed (attribute missing from simulated configuration)"
        else:
            snapshot[key] = "Not Available"
    return snapshot


def _is_configuration_already_compliant(
    current_cfg: dict[str, Any],
    recommended_cfg: dict[str, Any],
) -> bool:
    comparable_items = [
        (k, v) for k, v in recommended_cfg.items() if k != "note"
    ]
    if not comparable_items:
        return False
    for key, rec_val in comparable_items:
        if key not in current_cfg:
            return False
        cur_val = current_cfg[key]
        if isinstance(cur_val, str) and cur_val.startswith(("Not Available", "Not Assessed")):
            return False
        if key == "encryption":
            if str(cur_val).upper() not in ("AES256", "AWS_KMS", "AES-256 (SSE-KMS)"):
                return False
        elif cur_val != rec_val:
            return False
    return True


def build_finding_guidance(finding: SecurityFinding) -> dict[str, Any]:
    """
    Build structured, truthful remediation guidance for a finding using actual
    persisted CloudResource configuration, P5 priority/score, and P6 compliance mappings.
    Never invents missing config values and never mutates DB records.
    """
    resource: CloudResource | None = finding.resource
    raw_config = _safe_json_dict(resource.configuration_json if resource else None)
    playbook = _RULE_PLAYBOOKS.get(finding.rule_id or "")

    priority = finding.priority if finding.priority in PRIORITY_LABELS else "P3"
    priority_label = PRIORITY_LABELS[priority]
    resource_type = resource.resource_type if resource else "UNKNOWN"
    is_simulated_resource = bool(raw_config.get("simulated") is True)
    can_edit_s3 = resource_type == "S3_BUCKET" and is_simulated_resource

    if playbook:
        current_cfg = _extract_current_configuration(raw_config, playbook)
        related_controls = get_related_compliance_controls(playbook.rule_id)
        recommended_cfg = dict(playbook.recommended_config)
        return {
            "rule_id": playbook.rule_id,
            "guidance_title": playbook.guidance_title,
            "why_it_matters": playbook.why_it_matters,
            "security_impact": playbook.security_impact,
            "steps": list(playbook.steps),
            "current_configuration": current_cfg,
            "recommended_configuration": recommended_cfg,
            "operational_impact": playbook.operational_impact,
            "expected_outcome": playbook.expected_outcome,
            "related_compliance_controls": related_controls,
            "priority": priority,
            "priority_label": priority_label,
            "risk_score": round(float(finding.risk_score), 1),
            "is_already_compliant": _is_configuration_already_compliant(
                current_cfg, recommended_cfg
            ),
            "can_edit_simulated_config": can_edit_s3,
            "config_edit_mode": "S3_EDITOR_SUPPORTED" if can_edit_s3 else "GUIDANCE_ONLY",
            "simulation_notice": SIMULATION_GUIDANCE_NOTICE,
        }

    # Seeded / non-rule fallback (no rule_id; preserves seeded context honestly)
    current_cfg = (
        dict(raw_config)
        if raw_config
        else {"status": "Not Available (seeded demonstration snapshot)"}
    )
    return {
        "rule_id": finding.rule_id,
        "guidance_title": finding.recommendation or finding.title,
        "why_it_matters": (
            f"Seeded security demonstration issue ({finding.category}): {finding.description}"
        ),
        "security_impact": (
            f"Rated {finding.severity} severity ({finding.risk_score:.1f}/10, {priority_label}) "
            f"in category '{finding.category}'."
        ),
        "steps": [
            f"Inspect simulated resource '{resource.resource_name if resource else 'target'}' configuration in Cloud Resources.",
            f"Apply recommended hardening: {finding.recommendation}",
            "Review and approve/reject the change in Remediation Centre before recording any simulation action.",
        ],
        "current_configuration": current_cfg,
        "recommended_configuration": {
            "recommended_action": finding.recommendation,
            "note": "Seeded demonstration finding – verify equivalent ENGINE rule for live assessment tracking.",
        },
        "operational_impact": (
            "Review service dependencies on the affected resource before changing configuration in a production environment."
        ),
        "expected_outcome": (
            f"Addresses '{finding.title}' guidance in the local demonstration audit trail (does not auto-resolve seeded records)."
        ),
        "related_compliance_controls": [],
        "priority": priority,
        "priority_label": priority_label,
        "risk_score": round(float(finding.risk_score), 1),
        "can_edit_simulated_config": can_edit_s3,
        "config_edit_mode": "S3_EDITOR_SUPPORTED" if can_edit_s3 else "GUIDANCE_ONLY",
        "simulation_notice": SIMULATION_GUIDANCE_NOTICE,
    }


def propose_remediation_for_finding(
    db: Session,
    *,
    finding_id: int,
    current_user: User,
    note: str | None = None,
) -> RemediationAction:
    """
    Create a new PENDING simulated remediation proposal for an existing finding,
    preventing duplicate PENDING proposals for the same finding and logging an AuditLog event.
    """
    finding = (
        db.query(SecurityFinding)
        .options(joinedload(SecurityFinding.resource))
        .filter(SecurityFinding.id == finding_id)
        .first()
    )
    if not finding:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Security finding {finding_id} not found.",
        )

    if finding.status in ("RESOLVED", "ACCEPTED_RISK"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Cannot propose remediation for finding {finding.finding_code} because "
                f"its status is {finding.status.replace('_', ' ')}. No new remediation proposal is needed."
            ),
        )

    existing_pending = (
        db.query(RemediationAction)
        .filter(
            RemediationAction.finding_id == finding_id,
            RemediationAction.approval_status == "PENDING",
        )
        .first()
    )
    if existing_pending:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"A pending remediation proposal (REM-{existing_pending.id:03d}) "
                f"already exists for finding {finding.finding_code}."
            ),
        )

    guidance = build_finding_guidance(finding)
    now = datetime.now(timezone.utc)
    clean_note = (note or "").strip()
    resource_name = finding.resource.resource_name if finding.resource else "Unknown Resource"

    details_payload = {
        "preview_only": True,
        "simulated": True,
        "live_cloud_modified": False,
        "target_resource": resource_name,
        "rule_id": finding.rule_id,
        "source": finding.source,
        "priority": guidance["priority"],
        "risk_score": guidance["risk_score"],
        "current_configuration": guidance["current_configuration"],
        "recommended_configuration": guidance["recommended_configuration"],
        "expected_outcome": guidance["expected_outcome"],
        "proposer_note": clean_note or None,
    }

    remediation = RemediationAction(
        finding_id=finding.id,
        proposed_action=guidance["guidance_title"][:255],
        action_details_json=json.dumps(details_payload),
        approval_status="PENDING",
        execution_status="NOT_EXECUTED",
        created_at=now,
    )
    db.add(remediation)
    db.flush()

    db.add(
        AuditLog(
            user_id=current_user.id,
            action="REMEDIATION_PROPOSED_SIMULATED",
            entity_type="REMEDIATION_ACTION",
            entity_id=f"REM-{remediation.id:03d}",
            description=(
                f"Proposed simulated remediation for {finding.finding_code} on "
                f"{resource_name} (status PENDING; no resource modified)."
            ),
            metadata_json=json.dumps(
                {
                    "status": "PENDING",
                    "simulated": True,
                    "live_cloud_modified": False,
                    "finding_id": finding.id,
                    "finding_code": finding.finding_code,
                    "rule_id": finding.rule_id,
                    "priority": guidance["priority"],
                    "note": clean_note or None,
                }
            ),
            created_at=now,
        )
    )
    db.commit()

    loaded = (
        db.query(RemediationAction)
        .options(
            joinedload(RemediationAction.finding).joinedload(SecurityFinding.resource),
            joinedload(RemediationAction.approver),
        )
        .filter(RemediationAction.id == remediation.id)
        .first()
    )
    assert loaded is not None
    return loaded
