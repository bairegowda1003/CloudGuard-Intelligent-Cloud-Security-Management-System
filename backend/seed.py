"""
CloudGuard Phase 1 Deterministic Seed Script.

Populates cloudguard.db with realistic, clearly labelled demonstration data
for the local simulation environment. Running this script multiple times will
not create duplicate records.
"""

from datetime import datetime, timedelta, timezone
import json

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models import (
    ApplicationSetting,
    AuditLog,
    CloudAccount,
    CloudResource,
    RemediationAction,
    ScanRun,
    SecurityFinding,
    User,
)

BASE_TIME = datetime(2026, 12, 10, 10, 0, 0, tzinfo=timezone.utc)


def seed_database() -> None:
    db = SessionLocal()
    try:
        # 1. Demo User (idempotent check by email)
        demo_email = "admin@cloudguard.local"
        user = db.query(User).filter(User.email == demo_email).first()
        if not user:
            user = User(
                full_name="Aarav Nair (Demo Admin)",
                email=demo_email,
                password_hash=hash_password("CloudGuard@Demo1"),
                role="SECURITY_ADMIN",
                is_active=True,
                created_at=BASE_TIME - timedelta(days=30),
            )
            db.add(user)
            db.flush()

        # 2. Local Simulation Cloud Account (idempotent check by account_identifier)
        sim_identifier = "sim-local-0001-sandbox"
        account = (
            db.query(CloudAccount)
            .filter(CloudAccount.account_identifier == sim_identifier)
            .first()
        )
        if not account:
            account = CloudAccount(
                account_name="CloudGuard Local Simulation Sandbox",
                provider="LOCAL_SIMULATION",
                account_identifier=sim_identifier,
                environment_type="DEMONSTRATION",
                connection_status="NOT_CONFIGURED",
                region="us-east-1",
                created_at=BASE_TIME - timedelta(days=28),
                updated_at=BASE_TIME - timedelta(hours=2),
            )
            db.add(account)
            db.flush()

        # 3. Simulated Cloud Resources (14 realistic items across all 5 supported types)
        resource_specs = [
            {
                "resource_name": "cg-sim-customer-exports-s3",
                "resource_type": "S3_BUCKET",
                "resource_identifier": "sim:s3:::cg-sim-customer-exports-s3",
                "region": "us-east-1",
                "environment": "Production (Simulated)",
                "security_status": "MISCONFIGURED",
                "configuration": {
                    "simulated": True,
                    "public_access_block": False,
                    "acl": "public-read",
                    "encryption": "NONE",
                    "versioning": "Suspended",
                    "server_access_logging": False,
                },
                "days_ago": 14,
            },
            {
                "resource_name": "cg-sim-audit-archives-s3",
                "resource_type": "S3_BUCKET",
                "resource_identifier": "sim:s3:::cg-sim-audit-archives-s3",
                "region": "us-west-2",
                "environment": "Production (Simulated)",
                "security_status": "MISCONFIGURED",
                "configuration": {
                    "simulated": True,
                    "public_access_block": True,
                    "encryption": "NONE",
                    "versioning": "Enabled",
                    "server_access_logging": True,
                },
                "days_ago": 13,
            },
            {
                "resource_name": "cg-sim-app-backups-encrypted",
                "resource_type": "S3_BUCKET",
                "resource_identifier": "sim:s3:::cg-sim-app-backups-encrypted",
                "region": "us-east-1",
                "environment": "Production (Simulated)",
                "security_status": "SECURE",
                "configuration": {
                    "simulated": True,
                    "public_access_block": True,
                    "encryption": "AES-256 (SSE-KMS)",
                    "versioning": "Enabled",
                    "server_access_logging": True,
                },
                "days_ago": 12,
            },
            {
                "resource_name": "sim-devops-automation-user",
                "resource_type": "IAM_USER",
                "resource_identifier": "sim:iam::000000000000:user/sim-devops-automation-user",
                "region": "global",
                "environment": "Production (Simulated)",
                "security_status": "MISCONFIGURED",
                "configuration": {
                    "simulated": True,
                    "mfa_enabled": False,
                    "attached_policies": ["AdministratorAccess (Simulated)"],
                    "access_key_age_days": 184,
                },
                "days_ago": 11,
            },
            {
                "resource_name": "sim-legacy-reporting-bot",
                "resource_type": "IAM_USER",
                "resource_identifier": "sim:iam::000000000000:user/sim-legacy-reporting-bot",
                "region": "global",
                "environment": "Staging (Simulated)",
                "security_status": "MISCONFIGURED",
                "configuration": {
                    "simulated": True,
                    "mfa_enabled": True,
                    "attached_policies": ["ReadOnlyAccess (Simulated)"],
                    "access_key_age_days": 247,
                },
                "days_ago": 10,
            },
            {
                "resource_name": "sim-readonly-auditor",
                "resource_type": "IAM_USER",
                "resource_identifier": "sim:iam::000000000000:user/sim-readonly-auditor",
                "region": "global",
                "environment": "Production (Simulated)",
                "security_status": "SECURE",
                "configuration": {
                    "simulated": True,
                    "mfa_enabled": True,
                    "attached_policies": ["SecurityAuditViewOnly (Simulated)"],
                    "access_key_age_days": 24,
                },
                "days_ago": 9,
            },
            {
                "resource_name": "SimFullAdminWildcardPolicy",
                "resource_type": "IAM_POLICY",
                "resource_identifier": "sim:iam::000000000000:policy/SimFullAdminWildcardPolicy",
                "region": "global",
                "environment": "Production (Simulated)",
                "security_status": "MISCONFIGURED",
                "configuration": {
                    "simulated": True,
                    "statement_effect": "Allow",
                    "actions": ["*"],
                    "resources": ["*"],
                    "attached_entities": 2,
                },
                "days_ago": 9,
            },
            {
                "resource_name": "SimS3ReadScopedPolicy",
                "resource_type": "IAM_POLICY",
                "resource_identifier": "sim:iam::000000000000:policy/SimS3ReadScopedPolicy",
                "region": "global",
                "environment": "Production (Simulated)",
                "security_status": "SECURE",
                "configuration": {
                    "simulated": True,
                    "statement_effect": "Allow",
                    "actions": ["s3:GetObject", "s3:ListBucket"],
                    "resources": ["sim:s3:::cg-sim-app-backups-encrypted/*"],
                    "attached_entities": 1,
                },
                "days_ago": 8,
            },
            {
                "resource_name": "cg-sim-web-gateway-01",
                "resource_type": "EC2_INSTANCE",
                "resource_identifier": "sim-i-0a91f4c2b8e11001",
                "region": "us-east-1",
                "environment": "Production (Simulated)",
                "security_status": "MISCONFIGURED",
                "configuration": {
                    "simulated": True,
                    "instance_type": "t3.medium",
                    "public_ip": "203.0.113.14 (TEST-NET)",
                    "imdsv2_required": False,
                    "ebs_encrypted": True,
                    "detailed_monitoring": False,
                },
                "days_ago": 7,
            },
            {
                "resource_name": "cg-sim-analytics-worker-02",
                "resource_type": "EC2_INSTANCE",
                "resource_identifier": "sim-i-0b44e8a9c2d22002",
                "region": "eu-west-1",
                "environment": "Staging (Simulated)",
                "security_status": "MISCONFIGURED",
                "configuration": {
                    "simulated": True,
                    "instance_type": "t3.large",
                    "public_ip": None,
                    "imdsv2_required": True,
                    "ebs_encrypted": False,
                    "detailed_monitoring": True,
                },
                "days_ago": 6,
            },
            {
                "resource_name": "cg-sim-bastion-hardened",
                "resource_type": "EC2_INSTANCE",
                "resource_identifier": "sim-i-0c72d110f5a33003",
                "region": "us-east-1",
                "environment": "Production (Simulated)",
                "security_status": "SECURE",
                "configuration": {
                    "simulated": True,
                    "instance_type": "t3.small",
                    "public_ip": None,
                    "imdsv2_required": True,
                    "ebs_encrypted": True,
                    "ssm_session_manager": True,
                },
                "days_ago": 5,
            },
            {
                "resource_name": "cg-sim-sg-public-ssh-rdp",
                "resource_type": "SECURITY_GROUP",
                "resource_identifier": "sim-sg-0192837465abcdef0",
                "region": "us-east-1",
                "environment": "Production (Simulated)",
                "security_status": "MISCONFIGURED",
                "configuration": {
                    "simulated": True,
                    "ingress_rules": [
                        {"protocol": "tcp", "port": 22, "cidr": "0.0.0.0/0"},
                        {"protocol": "tcp", "port": 3389, "cidr": "0.0.0.0/0"},
                    ],
                    "vpc_id": "sim-vpc-1001",
                },
                "days_ago": 4,
            },
            {
                "resource_name": "cg-sim-sg-app-ports-wide",
                "resource_type": "SECURITY_GROUP",
                "resource_identifier": "sim-sg-0987654321fedcba1",
                "region": "eu-west-1",
                "environment": "Staging (Simulated)",
                "security_status": "MISCONFIGURED",
                "configuration": {
                    "simulated": True,
                    "ingress_rules": [
                        {"protocol": "tcp", "port": "8000-9090", "cidr": "0.0.0.0/0"},
                        {"protocol": "tcp", "port": 5432, "cidr": "0.0.0.0/0"},
                    ],
                    "vpc_id": "sim-vpc-2002",
                },
                "days_ago": 3,
            },
            {
                "resource_name": "cg-sim-sg-internal-alb",
                "resource_type": "SECURITY_GROUP",
                "resource_identifier": "sim-sg-0555666777888999a",
                "region": "us-east-1",
                "environment": "Production (Simulated)",
                "security_status": "SECURE",
                "configuration": {
                    "simulated": True,
                    "ingress_rules": [
                        {"protocol": "tcp", "port": 443, "cidr": "10.20.0.0/16"}
                    ],
                    "vpc_id": "sim-vpc-1001",
                },
                "days_ago": 2,
            },
        ]

        resources_by_name: dict[str, CloudResource] = {}
        for spec in resource_specs:
            existing = (
                db.query(CloudResource)
                .filter(CloudResource.resource_identifier == spec["resource_identifier"])
                .first()
            )
            if not existing:
                ts = BASE_TIME - timedelta(days=spec["days_ago"])
                existing = CloudResource(
                    cloud_account_id=account.id,
                    resource_name=spec["resource_name"],
                    resource_type=spec["resource_type"],
                    resource_identifier=spec["resource_identifier"],
                    region=spec["region"],
                    environment=spec["environment"],
                    configuration_json=json.dumps(spec["configuration"]),
                    security_status=spec["security_status"],
                    created_at=ts,
                    updated_at=BASE_TIME - timedelta(hours=4),
                )
                db.add(existing)
                db.flush()
            resources_by_name[spec["resource_name"]] = existing

        # 4. Seeded Historical Scan Runs (4 records for realistic trend & scan history)
        scan_specs = [
            {
                "scan_name": "SIM-BASELINE-001",
                "scan_type": "Full Posture Baseline (Simulated)",
                "scan_status": "COMPLETED",
                "total_resources": 10,
                "total_findings": 16,
                "critical_findings": 4,
                "high_findings": 6,
                "medium_findings": 4,
                "low_findings": 2,
                "days_ago": 21,
            },
            {
                "scan_name": "SIM-IAM-NET-002",
                "scan_type": "IAM & Network Assessment (Simulated)",
                "scan_status": "COMPLETED",
                "total_resources": 12,
                "total_findings": 14,
                "critical_findings": 3,
                "high_findings": 5,
                "medium_findings": 4,
                "low_findings": 2,
                "days_ago": 14,
            },
            {
                "scan_name": "SIM-STORAGE-003",
                "scan_type": "Storage & Encryption Audit (Simulated)",
                "scan_status": "COMPLETED",
                "total_resources": 14,
                "total_findings": 13,
                "critical_findings": 3,
                "high_findings": 4,
                "medium_findings": 4,
                "low_findings": 2,
                "days_ago": 7,
            },
            {
                "scan_name": "SIM-FULL-POSTURE-004",
                "scan_type": "Comprehensive Environment Assessment (Simulated)",
                "scan_status": "COMPLETED",
                "total_resources": 14,
                "total_findings": 12,
                "critical_findings": 3,
                "high_findings": 4,
                "medium_findings": 3,
                "low_findings": 2,
                "days_ago": 1,
            },
        ]

        scans_by_name: dict[str, ScanRun] = {}
        for spec in scan_specs:
            existing_scan = (
                db.query(ScanRun).filter(ScanRun.scan_name == spec["scan_name"]).first()
            )
            if not existing_scan:
                started = BASE_TIME - timedelta(days=spec["days_ago"], minutes=18)
                completed = BASE_TIME - timedelta(days=spec["days_ago"])
                existing_scan = ScanRun(
                    cloud_account_id=account.id,
                    scan_name=spec["scan_name"],
                    scan_type=spec["scan_type"],
                    scan_status=spec["scan_status"],
                    total_resources=spec["total_resources"],
                    total_findings=spec["total_findings"],
                    critical_findings=spec["critical_findings"],
                    high_findings=spec["high_findings"],
                    medium_findings=spec["medium_findings"],
                    low_findings=spec["low_findings"],
                    started_at=started,
                    completed_at=completed,
                )
                db.add(existing_scan)
                db.flush()
            scans_by_name[spec["scan_name"]] = existing_scan

        latest_scan = scans_by_name["SIM-FULL-POSTURE-004"]

        # 5. Seeded Security Findings (12 realistic findings across Critical/High/Medium/Low)
        finding_specs = [
            {
                "finding_code": "CG-SIM-001",
                "resource_name": "cg-sim-customer-exports-s3",
                "title": "Publicly accessible S3 bucket",
                "description": (
                    "Simulated S3 bucket 'cg-sim-customer-exports-s3' allows public read ACL "
                    "with S3 Block Public Access disabled. In a real AWS account, this exposes "
                    "sensitive object exports to unauthenticated internet requests."
                ),
                "category": "Storage Security",
                "severity": "CRITICAL",
                "risk_score": 9.6,
                "status": "OPEN",
                "evidence": {
                    "simulated_check": "S3_PUBLIC_ACCESS_PLACEHOLDER",
                    "acl": "public-read",
                    "block_public_acls": False,
                    "block_public_policy": False,
                },
                "recommendation": (
                    "Enable S3 Block Public Access at the bucket level and remove public-read ACLs "
                    "(Remediation preview available in Phase 2)."
                ),
                "hours_ago": 20,
            },
            {
                "finding_code": "CG-SIM-002",
                "resource_name": "cg-sim-sg-public-ssh-rdp",
                "title": "EC2 security group allows unrestricted inbound access",
                "description": (
                    "Simulated security group 'cg-sim-sg-public-ssh-rdp' permits inbound TCP "
                    "traffic on administrative ports 22 (SSH) and 3389 (RDP) from 0.0.0.0/0."
                ),
                "category": "Network Security",
                "severity": "CRITICAL",
                "risk_score": 9.4,
                "status": "OPEN",
                "evidence": {
                    "simulated_check": "EC2_SG_UNRESTRICTED_INGRESS",
                    "cidr_ipv4": "0.0.0.0/0",
                    "exposed_ports": [22, 3389],
                },
                "recommendation": (
                    "Restrict SSH/RDP ingress to corporate VPN CIDR blocks or replace direct access "
                    "with AWS Systems Manager Session Manager."
                ),
                "hours_ago": 22,
            },
            {
                "finding_code": "CG-SIM-003",
                "resource_name": "SimFullAdminWildcardPolicy",
                "title": "IAM policy grants wildcard administrative privileges (*:*)",
                "description": (
                    "Simulated IAM policy 'SimFullAdminWildcardPolicy' permits Action: '*' across "
                    "Resource: '*', violating least-privilege isolation."
                ),
                "category": "Identity & Access",
                "severity": "CRITICAL",
                "risk_score": 9.1,
                "status": "IN_PROGRESS",
                "evidence": {
                    "simulated_check": "IAM_WILDCARD_POLICY_PLACEHOLDER",
                    "effect": "Allow",
                    "action": "*",
                    "resource": "*",
                },
                "recommendation": (
                    "Scope policy statements to specific service actions and resource ARNs."
                ),
                "hours_ago": 26,
            },
            {
                "finding_code": "CG-SIM-004",
                "resource_name": "sim-devops-automation-user",
                "title": "IAM user with excessive permissions and MFA disabled",
                "description": (
                    "Simulated IAM user 'sim-devops-automation-user' holds AdministratorAccess "
                    "without hardware or virtual Multi-Factor Authentication enforced."
                ),
                "category": "Identity & Access",
                "severity": "HIGH",
                "risk_score": 8.4,
                "status": "OPEN",
                "evidence": {
                    "simulated_check": "IAM_USER_PRIVILEGE_MFA",
                    "mfa_active": False,
                    "policy": "AdministratorAccess (Simulated)",
                },
                "recommendation": (
                    "Enforce MFA for privileged IAM users and migrate automation workloads to short-lived IAM roles."
                ),
                "hours_ago": 28,
            },
            {
                "finding_code": "CG-SIM-005",
                "resource_name": "cg-sim-audit-archives-s3",
                "title": "S3 bucket encryption not enabled",
                "description": (
                    "Simulated S3 bucket 'cg-sim-audit-archives-s3' does not enforce default "
                    "server-side encryption (SSE-S3 or SSE-KMS) for stored objects."
                ),
                "category": "Data Protection",
                "severity": "HIGH",
                "risk_score": 7.9,
                "status": "OPEN",
                "evidence": {
                    "simulated_check": "S3_DEFAULT_ENCRYPTION",
                    "encryption_algorithm": "NONE",
                },
                "recommendation": (
                    "Configure default SSE-KMS encryption on the S3 bucket using a customer-managed key."
                ),
                "hours_ago": 30,
            },
            {
                "finding_code": "CG-SIM-006",
                "resource_name": "cg-sim-sg-app-ports-wide",
                "title": "Security group exposes unnecessary ports",
                "description": (
                    "Simulated security group 'cg-sim-sg-app-ports-wide' exposes application "
                    "range 8000-9090 and PostgreSQL port 5432 to 0.0.0.0/0."
                ),
                "category": "Network Security",
                "severity": "HIGH",
                "risk_score": 8.2,
                "status": "OPEN",
                "evidence": {
                    "simulated_check": "EC2_SG_EXCESSIVE_PORTS",
                    "ports": ["8000-9090", "5432"],
                    "source": "0.0.0.0/0",
                },
                "recommendation": (
                    "Remove public database port exposure and permit internal subnet traffic only."
                ),
                "hours_ago": 34,
            },
            {
                "finding_code": "CG-SIM-007",
                "resource_name": "sim-legacy-reporting-bot",
                "title": "IAM access key not rotated within 90 days",
                "description": (
                    "Simulated IAM user 'sim-legacy-reporting-bot' has an active access key "
                    "aged 247 days, exceeding the 90-day credential rotation policy."
                ),
                "category": "Identity & Access",
                "severity": "HIGH",
                "risk_score": 7.5,
                "status": "OPEN",
                "evidence": {
                    "simulated_check": "IAM_KEY_ROTATION_AGE",
                    "key_age_days": 247,
                    "policy_threshold_days": 90,
                },
                "recommendation": (
                    "Generate a new access key, update dependent services, and deactivate the expired key."
                ),
                "hours_ago": 38,
            },
            {
                "finding_code": "CG-SIM-008",
                "resource_name": "cg-sim-customer-exports-s3",
                "title": "Logging configuration missing on S3 bucket",
                "description": (
                    "Simulated S3 bucket 'cg-sim-customer-exports-s3' has server access logging "
                    "disabled, limiting forensic visibility into object reads and modifications."
                ),
                "category": "Logging & Monitoring",
                "severity": "MEDIUM",
                "risk_score": 5.8,
                "status": "OPEN",
                "evidence": {
                    "simulated_check": "S3_ACCESS_LOGGING",
                    "logging_enabled": False,
                },
                "recommendation": (
                    "Enable S3 server access logging or CloudTrail data events targeting an audit bucket."
                ),
                "hours_ago": 42,
            },
            {
                "finding_code": "CG-SIM-009",
                "resource_name": "cg-sim-analytics-worker-02",
                "title": "Attached EBS storage volume encryption disabled",
                "description": (
                    "Simulated EC2 instance 'cg-sim-analytics-worker-02' uses an unencrypted "
                    "block storage volume in eu-west-1."
                ),
                "category": "Data Protection",
                "severity": "MEDIUM",
                "risk_score": 6.1,
                "status": "OPEN",
                "evidence": {
                    "simulated_check": "EC2_EBS_ENCRYPTION",
                    "ebs_encrypted": False,
                },
                "recommendation": (
                    "Create an encrypted snapshot of the volume and re-attach an encrypted replacement volume."
                ),
                "hours_ago": 48,
            },
            {
                "finding_code": "CG-SIM-010",
                "resource_name": "cg-sim-web-gateway-01",
                "title": "EC2 instance metadata service v2 (IMDSv2) not enforced",
                "description": (
                    "Simulated EC2 instance 'cg-sim-web-gateway-01' permits IMDSv1 requests, "
                    "increasing SSRF credential-exposure risk."
                ),
                "category": "Compute Hardening",
                "severity": "MEDIUM",
                "risk_score": 5.4,
                "status": "IN_PROGRESS",
                "evidence": {
                    "simulated_check": "EC2_IMDSV2_REQUIRED",
                    "http_tokens": "optional",
                },
                "recommendation": (
                    "Set HttpTokens to 'required' on instance metadata options to enforce IMDSv2."
                ),
                "hours_ago": 52,
            },
            {
                "finding_code": "CG-SIM-011",
                "resource_name": "cg-sim-customer-exports-s3",
                "title": "S3 bucket object versioning suspended",
                "description": (
                    "Simulated S3 bucket 'cg-sim-customer-exports-s3' does not have object "
                    "versioning enabled for accidental deletion recovery."
                ),
                "category": "Storage Security",
                "severity": "LOW",
                "risk_score": 3.4,
                "status": "OPEN",
                "evidence": {
                    "simulated_check": "S3_VERSIONING",
                    "versioning_status": "Suspended",
                },
                "recommendation": (
                    "Enable S3 bucket versioning with lifecycle expiration rules for noncurrent versions."
                ),
                "hours_ago": 60,
            },
            {
                "finding_code": "CG-SIM-012",
                "resource_name": "cg-sim-web-gateway-01",
                "title": "EC2 detailed CloudWatch monitoring disabled",
                "description": (
                    "Simulated EC2 instance 'cg-sim-web-gateway-01' uses 5-minute basic metrics "
                    "instead of 1-minute detailed telemetry."
                ),
                "category": "Logging & Monitoring",
                "severity": "LOW",
                "risk_score": 2.6,
                "status": "RESOLVED",
                "evidence": {
                    "simulated_check": "EC2_DETAILED_MONITORING",
                    "monitoring_state": "disabled",
                },
                "recommendation": (
                    "Enable detailed monitoring on production compute instances."
                ),
                "hours_ago": 72,
                "resolved_hours_ago": 12,
            },
        ]

        findings_by_code: dict[str, SecurityFinding] = {}
        for spec in finding_specs:
            existing_finding = (
                db.query(SecurityFinding)
                .filter(SecurityFinding.finding_code == spec["finding_code"])
                .first()
            )
            if not existing_finding:
                res = resources_by_name[spec["resource_name"]]
                detected = BASE_TIME - timedelta(hours=spec["hours_ago"])
                resolved = (
                    BASE_TIME - timedelta(hours=spec["resolved_hours_ago"])
                    if "resolved_hours_ago" in spec
                    else None
                )
                existing_finding = SecurityFinding(
                    scan_run_id=latest_scan.id,
                    resource_id=res.id,
                    finding_code=spec["finding_code"],
                    title=spec["title"],
                    description=spec["description"],
                    category=spec["category"],
                    severity=spec["severity"],
                    risk_score=spec["risk_score"],
                    status=spec["status"],
                    evidence_json=json.dumps(spec["evidence"]),
                    recommendation=spec["recommendation"],
                    detected_at=detected,
                    resolved_at=resolved,
                )
                db.add(existing_finding)
                db.flush()
            findings_by_code[spec["finding_code"]] = existing_finding

        # 6. Remediation Preview Records (5 records covering Pending, Approved/Success, Rejected)
        remediation_specs = [
            {
                "finding_code": "CG-SIM-001",
                "proposed_action": "Enable S3 Block Public Access & set private ACL (Preview)",
                "details": {
                    "preview_only": True,
                    "target_resource": "cg-sim-customer-exports-s3",
                    "planned_api_call": "s3:PutPublicAccessBlock (Phase 2)",
                    "impact": "Blocks unauthenticated public object reads",
                },
                "approval_status": "PENDING",
                "approved_by": None,
                "execution_status": "NOT_EXECUTED",
                "execution_result": None,
                "hours_ago": 16,
            },
            {
                "finding_code": "CG-SIM-002",
                "proposed_action": "Revoke 0.0.0.0/0 ingress rules on TCP 22 and 3389 (Preview)",
                "details": {
                    "preview_only": True,
                    "target_resource": "cg-sim-sg-public-ssh-rdp",
                    "planned_api_call": "ec2:RevokeSecurityGroupIngress (Phase 2)",
                    "impact": "Closes public SSH/RDP exposure immediately",
                },
                "approval_status": "PENDING",
                "approved_by": None,
                "execution_status": "NOT_EXECUTED",
                "execution_result": None,
                "hours_ago": 15,
            },
            {
                "finding_code": "CG-SIM-005",
                "proposed_action": "Apply default SSE-KMS encryption policy to S3 bucket (Preview)",
                "details": {
                    "preview_only": True,
                    "target_resource": "cg-sim-audit-archives-s3",
                    "planned_api_call": "s3:PutBucketEncryption (Phase 2)",
                },
                "approval_status": "APPROVED",
                "approved_by": user.id,
                "execution_status": "NOT_EXECUTED",
                "execution_result": "Approved in preview queue; awaiting Phase 2 execution engine.",
                "hours_ago": 12,
            },
            {
                "finding_code": "CG-SIM-012",
                "proposed_action": "Enable detailed monitoring telemetry on EC2 gateway (Simulated Completed)",
                "details": {
                    "preview_only": True,
                    "target_resource": "cg-sim-web-gateway-01",
                    "planned_api_call": "ec2:MonitorInstances (Simulated)",
                },
                "approval_status": "APPROVED",
                "approved_by": user.id,
                "execution_status": "SUCCESS",
                "execution_result": "Seeded demonstration completion record (no live AWS call made).",
                "hours_ago": 18,
            },
            {
                "finding_code": "CG-SIM-011",
                "proposed_action": "Enable S3 Object Versioning with 30-day retention (Preview)",
                "details": {
                    "preview_only": True,
                    "target_resource": "cg-sim-customer-exports-s3",
                    "reason_rejected": "Deferred until lifecycle retention budget review",
                },
                "approval_status": "REJECTED",
                "approved_by": user.id,
                "execution_status": "NOT_EXECUTED",
                "execution_result": "Rejected by demo administrator during triage preview.",
                "hours_ago": 24,
            },
        ]

        if db.query(RemediationAction).count() == 0:
            for spec in remediation_specs:
                finding = findings_by_code[spec["finding_code"]]
                created = BASE_TIME - timedelta(hours=spec["hours_ago"])
                approved_at = (
                    created + timedelta(hours=1) if spec["approved_by"] is not None else None
                )
                executed_at = (
                    created + timedelta(hours=2)
                    if spec["execution_status"] == "SUCCESS"
                    else None
                )
                db.add(
                    RemediationAction(
                        finding_id=finding.id,
                        proposed_action=spec["proposed_action"],
                        action_details_json=json.dumps(spec["details"]),
                        approval_status=spec["approval_status"],
                        approved_by=spec["approved_by"],
                        approved_at=approved_at,
                        execution_status=spec["execution_status"],
                        executed_at=executed_at,
                        execution_result=spec["execution_result"],
                        created_at=created,
                    )
                )

        # 7. Audit Logs (7 local demonstration records)
        audit_specs = [
            {
                "action": "DEMO_SESSION_INITIALIZED",
                "entity_type": "SYSTEM",
                "entity_id": "phase-1",
                "description": "Initialized CloudGuard Local Simulation workspace and SQLite schema.",
                "metadata": {"status": "SUCCESS", "environment": "LOCAL_SIMULATION"},
                "hours_ago": 48,
            },
            {
                "action": "SIMULATION_INVENTORY_LOADED",
                "entity_type": "CLOUD_ACCOUNT",
                "entity_id": sim_identifier,
                "description": "Loaded 14 simulated cloud resources into local demonstration database.",
                "metadata": {"status": "SUCCESS", "resource_count": 14},
                "hours_ago": 36,
            },
            {
                "action": "SCAN_RECORD_ARCHIVED",
                "entity_type": "SCAN_RUN",
                "entity_id": "SIM-FULL-POSTURE-004",
                "description": "Recorded seeded posture assessment snapshot (12 findings).",
                "metadata": {"status": "COMPLETED", "simulated": True},
                "hours_ago": 24,
            },
            {
                "action": "FINDING_TRIAGED",
                "entity_type": "SECURITY_FINDING",
                "entity_id": "CG-SIM-003",
                "description": "Marked finding CG-SIM-003 as IN_PROGRESS for IAM policy scoping review.",
                "metadata": {"status": "SUCCESS", "previous_status": "OPEN"},
                "hours_ago": 19,
            },
            {
                "action": "REMEDIATION_APPROVED_PREVIEW",
                "entity_type": "REMEDIATION_ACTION",
                "entity_id": "REM-003",
                "description": "Approved simulated remediation preview for SSE-KMS encryption on cg-sim-audit-archives-s3.",
                "metadata": {"status": "APPROVED", "preview_only": True},
                "hours_ago": 11,
            },
            {
                "action": "REMEDIATION_REJECTED_PREVIEW",
                "entity_type": "REMEDIATION_ACTION",
                "entity_id": "REM-005",
                "description": "Rejected S3 versioning preview pending lifecycle policy budget approval.",
                "metadata": {"status": "REJECTED", "preview_only": True},
                "hours_ago": 8,
            },
            {
                "action": "AWS_CONNECTION_CHECK",
                "entity_type": "CLOUD_INTEGRATION",
                "entity_id": "aws-provider",
                "description": "Verified AWS integration remains disabled in Phase 1 (Not configured).",
                "metadata": {"status": "NOT_CONFIGURED", "phase": 1},
                "hours_ago": 2,
            },
        ]

        if db.query(AuditLog).count() == 0:
            for spec in audit_specs:
                db.add(
                    AuditLog(
                        user_id=user.id,
                        action=spec["action"],
                        entity_type=spec["entity_type"],
                        entity_id=spec["entity_id"],
                        description=spec["description"],
                        metadata_json=json.dumps(spec["metadata"]),
                        created_at=BASE_TIME - timedelta(hours=spec["hours_ago"]),
                    )
                )

        # 8. Application Settings
        default_settings = {
            "environment_mode": "LOCAL_SIMULATION",
            "cloud_connection_status": "NOT_CONFIGURED",
            "active_phase": "Phase 1 – Frontend & Database Foundation",
            "planned_provider": "AWS (Planned for Phase 2)",
            "demo_banner_visible": "true",
            "default_table_page_size": "20",
            "risk_score_threshold_critical": "9.0",
            "audit_retention_days": "90",
        }
        for key, value in default_settings.items():
            existing_setting = (
                db.query(ApplicationSetting)
                .filter(ApplicationSetting.setting_key == key)
                .first()
            )
            if not existing_setting:
                db.add(
                    ApplicationSetting(
                        setting_key=key,
                        setting_value=value,
                        updated_at=BASE_TIME,
                    )
                )

        db.commit()
        print("CloudGuard Phase 1 database seeded successfully.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
