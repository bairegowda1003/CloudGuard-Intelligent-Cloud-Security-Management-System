from app.engine.rules.helpers import build_rule_result, not_assessed_missing
from app.engine.types import NormalizedResource, RuleDefinition, RuleEvaluationResult

_EXCESSIVE_TOKENS = (
    "administratoraccess",
    "poweruseraccess",
    "iamfullaccess",
    "fullaccess",
    "*:*",
)


def evaluate_iam_001(resource: NormalizedResource) -> RuleEvaluationResult:
    statements = resource.normalized.get("statements")
    wildcard_flag = resource.normalized.get("wildcard_permissions")
    admin_flag = resource.normalized.get("administrative_access")

    if statements is None and wildcard_flag is None and admin_flag is None:
        return not_assessed_missing(IAM_001_RULE, resource, "policy_document/actions/resources")

    matches: list[dict] = []
    for stmt in statements or []:
        if stmt.get("effect", "").lower() == "allow":
            actions = [a.lower() for a in stmt.get("actions", [])]
            resources = [r.lower() for r in stmt.get("resources", [])]
            has_wildcard_action = any(a in ("*", "*:*") for a in actions)
            has_wildcard_resource = any(r == "*" for r in resources)
            if has_wildcard_action and has_wildcard_resource:
                matches.append(stmt)

    if matches or wildcard_flag is True or admin_flag is True:
        return build_rule_result(
            IAM_001_RULE,
            "FAIL",
            title="IAM policy grants wildcard administrative privileges (*:*)",
            description=(
                f"Simulated IAM policy '{resource.resource_name}' permits unrestricted "
                f"administrative actions ('*') across all resources ('*')."
            ),
            evidence={
                "rule_id": "IAM-001",
                "simulated_environment": "LOCAL_SIMULATION",
                "matching_statements": matches,
                "wildcard_permissions": wildcard_flag,
                "administrative_access": admin_flag,
            },
        )

    return build_rule_result(
        IAM_001_RULE,
        "PASS",
        title="IAM policy avoids wildcard administrative access",
        description=f"Simulated IAM policy '{resource.resource_name}' scopes permissions cleanly.",
        evidence={"rule_id": "IAM-001", "simulated_environment": "LOCAL_SIMULATION", "compliant": True},
    )


def evaluate_iam_002(resource: NormalizedResource) -> RuleEvaluationResult:
    mfa_enabled = resource.normalized.get("mfa_enabled")
    if mfa_enabled is None:
        return not_assessed_missing(IAM_002_RULE, resource, "mfa_enabled")

    if mfa_enabled is False:
        return build_rule_result(
            IAM_002_RULE,
            "FAIL",
            title="IAM user does not have Multi-Factor Authentication (MFA) enabled",
            description=(
                f"Simulated IAM user '{resource.resource_name}' has mfa_enabled=false, "
                "increasing credential compromise impact."
            ),
            evidence={
                "rule_id": "IAM-002",
                "simulated_environment": "LOCAL_SIMULATION",
                "mfa_enabled": False,
            },
        )

    return build_rule_result(
        IAM_002_RULE,
        "PASS",
        title="IAM user has MFA enabled",
        description=f"Simulated IAM user '{resource.resource_name}' enforces MFA.",
        evidence={"rule_id": "IAM-002", "simulated_environment": "LOCAL_SIMULATION", "mfa_enabled": True},
    )


def evaluate_iam_003(resource: NormalizedResource) -> RuleEvaluationResult:
    permissions = resource.normalized.get("permissions")
    if permissions is None:
        return not_assessed_missing(IAM_003_RULE, resource, "permissions/attached_policies")

    excessive = [
        p
        for p in permissions
        if p.strip() == "*" or any(tok in p.lower() for tok in _EXCESSIVE_TOKENS)
    ]
    if excessive:
        return build_rule_result(
            IAM_003_RULE,
            "FAIL",
            title="IAM user holds excessive or administrative permissions",
            description=(
                f"Simulated IAM user '{resource.resource_name}' has overly permissive "
                f"privileges attached ({', '.join(excessive)}), violating least privilege."
            ),
            evidence={
                "rule_id": "IAM-003",
                "simulated_environment": "LOCAL_SIMULATION",
                "excessive_permissions": excessive,
                "all_permissions": permissions,
            },
        )

    return build_rule_result(
        IAM_003_RULE,
        "PASS",
        title="IAM user follows least-privilege scoping",
        description=f"Simulated IAM user '{resource.resource_name}' has scoped permissions.",
        evidence={"rule_id": "IAM-003", "simulated_environment": "LOCAL_SIMULATION", "permissions": permissions},
    )


def evaluate_iam_004(resource: NormalizedResource) -> RuleEvaluationResult:
    age_days = resource.normalized.get("access_key_age_days")
    if age_days is None:
        return not_assessed_missing(IAM_004_RULE, resource, "access_key_age_days")

    if age_days > 90:
        return build_rule_result(
            IAM_004_RULE,
            "FAIL",
            title="IAM access key not rotated within 90 days",
            description=(
                f"Simulated IAM user '{resource.resource_name}' has an access key aged "
                f"{int(age_days)} days, exceeding the 90-day rotation threshold."
            ),
            evidence={
                "rule_id": "IAM-004",
                "simulated_environment": "LOCAL_SIMULATION",
                "access_key_age_days": int(age_days),
                "threshold_days": 90,
            },
        )

    return build_rule_result(
        IAM_004_RULE,
        "PASS",
        title="IAM access key within rotation policy",
        description=f"Simulated IAM user '{resource.resource_name}' access key age is {int(age_days)} days.",
        evidence={"rule_id": "IAM-004", "simulated_environment": "LOCAL_SIMULATION", "access_key_age_days": int(age_days)},
    )


IAM_001_RULE = RuleDefinition(
    rule_id="IAM-001",
    rule_name="Wildcard Administrative Policy Permissions",
    resource_category="IAM_POLICY",
    category="Identity & Access",
    severity="CRITICAL",
    risk_score=9.5,
    description="Detects IAM policies granting Allow with wildcard '*' actions on '*' resources.",
    recommendation="Replace wildcard '*:*' statements with scoped service actions and explicit resource ARNs.",
    enabled=True,
    evaluator=evaluate_iam_001,
)

IAM_002_RULE = RuleDefinition(
    rule_id="IAM-002",
    rule_name="IAM User MFA Enforcement",
    resource_category="IAM_USER",
    category="Identity & Access",
    severity="HIGH",
    risk_score=8.4,
    description="Detects IAM users operating without Multi-Factor Authentication (MFA) enabled.",
    recommendation="Enable hardware or virtual MFA for the IAM user or replace long-lived users with short-lived federated roles.",
    enabled=True,
    evaluator=evaluate_iam_002,
)

IAM_003_RULE = RuleDefinition(
    rule_id="IAM-003",
    rule_name="Excessive IAM User Permissions",
    resource_category="IAM_USER",
    category="Identity & Access",
    severity="HIGH",
    risk_score=8.0,
    description="Detects IAM users holding AdministratorAccess, PowerUserAccess, FullAccess, or wildcard privileges.",
    recommendation="Detach broad administrative policies and apply role-based least-privilege permissions.",
    enabled=True,
    evaluator=evaluate_iam_003,
)

IAM_004_RULE = RuleDefinition(
    rule_id="IAM-004",
    rule_name="IAM Access Key Rotation (>90 Days)",
    resource_category="IAM_USER",
    category="Identity & Access",
    severity="HIGH",
    risk_score=7.5,
    description="Detects IAM access keys older than 90 days that have not been rotated.",
    recommendation="Rotate IAM access keys every 90 days or migrate workloads to temporary STS role credentials.",
    enabled=True,
    evaluator=evaluate_iam_004,
)

IAM_RULES = [IAM_001_RULE, IAM_002_RULE, IAM_003_RULE, IAM_004_RULE]
