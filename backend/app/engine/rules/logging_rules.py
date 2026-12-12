from app.engine.rules.helpers import build_rule_result, not_assessed_missing
from app.engine.types import NormalizedResource, RuleDefinition, RuleEvaluationResult


def evaluate_log_001(resource: NormalizedResource) -> RuleEvaluationResult:
    audit_logging = resource.normalized.get("audit_logging_enabled")
    if audit_logging is None:
        return not_assessed_missing(LOG_001_RULE, resource, "audit_logging_enabled")

    if audit_logging is False:
        return build_rule_result(
            LOG_001_RULE,
            "FAIL",
            title="Resource audit logging configuration disabled or missing",
            description=(
                f"Simulated resource '{resource.resource_name}' ({resource.resource_type}) "
                "has audit/telemetry logging explicitly disabled in its configuration."
            ),
            evidence={
                "rule_id": "LOG-001",
                "simulated_environment": "LOCAL_SIMULATION",
                "audit_logging_enabled": False,
                "resource_type": resource.resource_type,
            },
        )

    return build_rule_result(
        LOG_001_RULE,
        "PASS",
        title="Resource audit logging enabled",
        description=f"Simulated resource '{resource.resource_name}' has audit logging enabled.",
        evidence={"rule_id": "LOG-001", "simulated_environment": "LOCAL_SIMULATION", "audit_logging_enabled": True},
    )


LOG_001_RULE = RuleDefinition(
    rule_id="LOG-001",
    rule_name="Resource Audit Logging Configuration",
    resource_category="ALL",
    category="Logging & Monitoring",
    severity="HIGH",
    risk_score=7.2,
    description="Detects disabled audit logging, flow logs, or CloudTrail configuration on resources that expose logging attributes.",
    recommendation="Enable centralized audit logging / VPC flow logs and retain immutable telemetry.",
    enabled=True,
    evaluator=evaluate_log_001,
)

LOGGING_RULES = [LOG_001_RULE]
