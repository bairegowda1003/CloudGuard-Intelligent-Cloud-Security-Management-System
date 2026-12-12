from app.engine.rules.helpers import build_rule_result, not_assessed_missing
from app.engine.types import NormalizedResource, RuleDefinition, RuleEvaluationResult

_TCP_COMPATIBLE = {"tcp", "all", "-1", "*"}
_SENSITIVE_PUBLIC_PORTS = {21, 23, 1433, 3306, 5432, 6379, 27017}


def _port_exposed_public(rules: list[dict], port: int) -> list[dict]:
    return [
        r
        for r in rules
        if r.get("is_public")
        and r.get("protocol") in _TCP_COMPATIBLE
        and r["from_port"] <= port <= r["to_port"]
    ]


def evaluate_net_001(resource: NormalizedResource) -> RuleEvaluationResult:
    rules = resource.normalized.get("inbound_rules")
    if rules is None:
        return not_assessed_missing(NET_001_RULE, resource, "inbound_rules")

    exposed = _port_exposed_public(rules, 22)
    if exposed:
        return build_rule_result(
            NET_001_RULE,
            "FAIL",
            title="Security group allows unrestricted public SSH access (port 22)",
            description=(
                f"Simulated security group '{resource.resource_name}' allows inbound SSH "
                f"from unrestricted internet sources ({', '.join(r['cidr'] for r in exposed)})."
            ),
            evidence={
                "rule_id": "NET-001",
                "simulated_environment": "LOCAL_SIMULATION",
                "exposed_rules": exposed,
            },
        )

    return build_rule_result(
        NET_001_RULE,
        "PASS",
        title="Security group restricts public SSH access",
        description=f"Simulated security group '{resource.resource_name}' does not expose port 22 publicly.",
        evidence={"rule_id": "NET-001", "simulated_environment": "LOCAL_SIMULATION", "rules_checked": len(rules)},
    )


def evaluate_net_002(resource: NormalizedResource) -> RuleEvaluationResult:
    rules = resource.normalized.get("inbound_rules")
    if rules is None:
        return not_assessed_missing(NET_002_RULE, resource, "inbound_rules")

    exposed = _port_exposed_public(rules, 3389)
    if exposed:
        return build_rule_result(
            NET_002_RULE,
            "FAIL",
            title="Security group allows unrestricted public RDP access (port 3389)",
            description=(
                f"Simulated security group '{resource.resource_name}' allows inbound RDP "
                f"from unrestricted internet sources ({', '.join(r['cidr'] for r in exposed)})."
            ),
            evidence={
                "rule_id": "NET-002",
                "simulated_environment": "LOCAL_SIMULATION",
                "exposed_rules": exposed,
            },
        )

    return build_rule_result(
        NET_002_RULE,
        "PASS",
        title="Security group restricts public RDP access",
        description=f"Simulated security group '{resource.resource_name}' does not expose port 3389 publicly.",
        evidence={"rule_id": "NET-002", "simulated_environment": "LOCAL_SIMULATION", "rules_checked": len(rules)},
    )


def evaluate_net_003(resource: NormalizedResource) -> RuleEvaluationResult:
    rules = resource.normalized.get("inbound_rules")
    if rules is None:
        return not_assessed_missing(NET_003_RULE, resource, "inbound_rules")

    broad_rules: list[dict] = []
    for r in rules:
        if not r.get("is_public"):
            continue
        span = r["to_port"] - r["from_port"]
        # Single SSH (22) and RDP (3389) exposures are specifically classified under NET-001 / NET-002
        if span == 0 and r["from_port"] in (22, 3389):
            continue
        is_broad_range = span >= 10 or r.get("protocol") in ("all", "-1", "*")
        exposes_sensitive_service = any(
            r["from_port"] <= p <= r["to_port"] for p in _SENSITIVE_PUBLIC_PORTS
        )
        if is_broad_range or exposes_sensitive_service:
            broad_rules.append(r)

    if broad_rules:
        return build_rule_result(
            NET_003_RULE,
            "FAIL",
            title="Security group exposes unnecessarily broad public port ranges or services",
            description=(
                f"Simulated security group '{resource.resource_name}' permits public internet "
                "ingress over wide port ranges or sensitive database/management ports."
            ),
            evidence={
                "rule_id": "NET-003",
                "simulated_environment": "LOCAL_SIMULATION",
                "broad_or_sensitive_public_rules": broad_rules,
            },
        )

    return build_rule_result(
        NET_003_RULE,
        "PASS",
        title="Security group scopes inbound port ranges appropriately",
        description=f"Simulated security group '{resource.resource_name}' has no broad public port exposure.",
        evidence={"rule_id": "NET-003", "simulated_environment": "LOCAL_SIMULATION", "rules_checked": len(rules)},
    )


NET_001_RULE = RuleDefinition(
    rule_id="NET-001",
    rule_name="Unrestricted Public SSH Access (Port 22)",
    resource_category="SECURITY_GROUP",
    category="Network Security",
    severity="CRITICAL",
    risk_score=9.4,
    description="Detects security groups allowing TCP/all ingress on port 22 from 0.0.0.0/0 or ::/0.",
    recommendation="Revoke public 0.0.0.0/0 and ::/0 SSH ingress and use VPN, bastion allowlists, or Session Manager.",
    enabled=True,
    evaluator=evaluate_net_001,
)

NET_002_RULE = RuleDefinition(
    rule_id="NET-002",
    rule_name="Unrestricted Public RDP Access (Port 3389)",
    resource_category="SECURITY_GROUP",
    category="Network Security",
    severity="CRITICAL",
    risk_score=9.3,
    description="Detects security groups allowing TCP/all ingress on port 3389 from 0.0.0.0/0 or ::/0.",
    recommendation="Revoke unrestricted RDP ingress and restrict remote desktop access to private corporate CIDRs.",
    enabled=True,
    evaluator=evaluate_net_002,
)

NET_003_RULE = RuleDefinition(
    rule_id="NET-003",
    rule_name="Broad Public Inbound Port Range Exposure",
    resource_category="SECURITY_GROUP",
    category="Network Security",
    severity="HIGH",
    risk_score=8.2,
    description="Detects security groups exposing broad public port ranges or database/management ports to public CIDRs while ignoring internal RFC-1918 traffic.",
    recommendation="Replace broad public port ranges with explicit service ports scoped to private VPC/internal CIDRs.",
    enabled=True,
    evaluator=evaluate_net_003,
)

NETWORK_RULES = [NET_001_RULE, NET_002_RULE, NET_003_RULE]
