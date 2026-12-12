from typing import Any

from app.engine.types import NormalizedResource, RuleDefinition, RuleEvaluationResult, RuleOutcome


def build_rule_result(
    rule: RuleDefinition,
    status: RuleOutcome,
    *,
    title: str,
    description: str,
    evidence: dict[str, Any],
) -> RuleEvaluationResult:
    return RuleEvaluationResult(
        rule_id=rule.rule_id,
        rule_name=rule.rule_name,
        resource_category=rule.resource_category,
        category=rule.category,
        severity=rule.severity,
        risk_score=rule.risk_score,
        status=status,
        title=title,
        description=description,
        evidence=evidence,
        recommendation=rule.recommendation,
    )


def not_assessed_missing(
    rule: RuleDefinition,
    resource: NormalizedResource,
    missing_field: str,
) -> RuleEvaluationResult:
    return build_rule_result(
        rule,
        "NOT_ASSESSED",
        title=f"{rule.rule_name} (Not Assessed)",
        description=(
            f"Rule {rule.rule_id} could not assess simulated resource "
            f"'{resource.resource_name}' because '{missing_field}' is missing or invalid."
        ),
        evidence={
            "rule_id": rule.rule_id,
            "simulated_environment": "LOCAL_SIMULATION",
            "assessment_state": "NOT_ASSESSED",
            "missing_or_invalid_field": missing_field,
            "validation_errors": resource.validation_errors,
        },
    )
