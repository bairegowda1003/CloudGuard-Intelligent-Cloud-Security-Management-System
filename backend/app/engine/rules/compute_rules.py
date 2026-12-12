from app.engine.rules.helpers import build_rule_result, not_assessed_missing
from app.engine.types import NormalizedResource, RuleDefinition, RuleEvaluationResult


def evaluate_cmp_001(resource: NormalizedResource) -> RuleEvaluationResult:
    imdsv2 = resource.normalized.get("imdsv2_required")
    if imdsv2 is None:
        return not_assessed_missing(CMP_001_RULE, resource, "imdsv2_required")

    if imdsv2 is False:
        return build_rule_result(
            CMP_001_RULE,
            "FAIL",
            title="EC2 instance metadata service v2 (IMDSv2) not enforced",
            description=(
                f"Simulated EC2 instance '{resource.resource_name}' permits IMDSv1 requests, "
                "increasing SSRF credential-theft exposure."
            ),
            evidence={
                "rule_id": "CMP-001",
                "simulated_environment": "LOCAL_SIMULATION",
                "imdsv2_required": False,
            },
        )

    return build_rule_result(
        CMP_001_RULE,
        "PASS",
        title="EC2 instance enforces IMDSv2",
        description=f"Simulated EC2 instance '{resource.resource_name}' requires IMDSv2 session tokens.",
        evidence={"rule_id": "CMP-001", "simulated_environment": "LOCAL_SIMULATION", "imdsv2_required": True},
    )


def evaluate_cmp_002(resource: NormalizedResource) -> RuleEvaluationResult:
    ebs_encrypted = resource.normalized.get("ebs_encryption_enabled")
    if ebs_encrypted is None:
        return not_assessed_missing(CMP_002_RULE, resource, "ebs_encryption_enabled")

    if ebs_encrypted is False:
        return build_rule_result(
            CMP_002_RULE,
            "FAIL",
            title="EC2 instance attached EBS storage unencrypted",
            description=(
                f"Simulated EC2 instance '{resource.resource_name}' uses an unencrypted "
                "EBS storage configuration."
            ),
            evidence={
                "rule_id": "CMP-002",
                "simulated_environment": "LOCAL_SIMULATION",
                "ebs_encryption_enabled": False,
            },
        )

    return build_rule_result(
        CMP_002_RULE,
        "PASS",
        title="EC2 instance EBS storage encrypted",
        description=f"Simulated EC2 instance '{resource.resource_name}' enforces EBS encryption.",
        evidence={"rule_id": "CMP-002", "simulated_environment": "LOCAL_SIMULATION", "ebs_encryption_enabled": True},
    )


def evaluate_cmp_003(resource: NormalizedResource) -> RuleEvaluationResult:
    monitoring = resource.normalized.get("detailed_monitoring_enabled")
    if monitoring is None:
        return not_assessed_missing(CMP_003_RULE, resource, "detailed_monitoring_enabled")

    if monitoring is False:
        return build_rule_result(
            CMP_003_RULE,
            "FAIL",
            title="EC2 detailed monitoring disabled",
            description=(
                f"Simulated EC2 instance '{resource.resource_name}' does not have 1-minute "
                "detailed CloudWatch monitoring enabled."
            ),
            evidence={
                "rule_id": "CMP-003",
                "simulated_environment": "LOCAL_SIMULATION",
                "detailed_monitoring_enabled": False,
            },
        )

    return build_rule_result(
        CMP_003_RULE,
        "PASS",
        title="EC2 detailed monitoring enabled",
        description=f"Simulated EC2 instance '{resource.resource_name}' has detailed monitoring enabled.",
        evidence={"rule_id": "CMP-003", "simulated_environment": "LOCAL_SIMULATION", "detailed_monitoring_enabled": True},
    )


CMP_001_RULE = RuleDefinition(
    rule_id="CMP-001",
    rule_name="EC2 Instance Metadata Service v2 (IMDSv2)",
    resource_category="EC2_INSTANCE",
    category="Compute Hardening",
    severity="MEDIUM",
    risk_score=5.4,
    description="Detects EC2 instances that permit IMDSv1 instead of enforcing IMDSv2 session tokens.",
    recommendation="Set HttpTokens to 'required' on the EC2 instance metadata options.",
    enabled=True,
    evaluator=evaluate_cmp_001,
)

CMP_002_RULE = RuleDefinition(
    rule_id="CMP-002",
    rule_name="EC2 EBS Volume Encryption",
    resource_category="EC2_INSTANCE",
    category="Data Protection",
    severity="MEDIUM",
    risk_score=6.1,
    description="Detects EC2 instances with unencrypted EBS volumes.",
    recommendation="Enable EBS encryption by default and migrate unencrypted volumes via encrypted snapshots.",
    enabled=True,
    evaluator=evaluate_cmp_002,
)

CMP_003_RULE = RuleDefinition(
    rule_id="CMP-003",
    rule_name="EC2 Detailed Monitoring Telemetry",
    resource_category="EC2_INSTANCE",
    category="Logging & Monitoring",
    severity="LOW",
    risk_score=2.6,
    description="Detects EC2 instances where 1-minute detailed monitoring is disabled.",
    recommendation="Enable detailed CloudWatch monitoring on critical compute instances.",
    enabled=True,
    evaluator=evaluate_cmp_003,
)

COMPUTE_RULES = [CMP_001_RULE, CMP_002_RULE, CMP_003_RULE]
