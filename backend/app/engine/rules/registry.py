from app.engine.rules.compute_rules import COMPUTE_RULES
from app.engine.rules.iam_rules import IAM_RULES
from app.engine.rules.logging_rules import LOGGING_RULES
from app.engine.rules.network_rules import NETWORK_RULES
from app.engine.rules.storage_rules import STORAGE_RULES
from app.engine.types import RuleDefinition

ALL_RULES: list[RuleDefinition] = [
    *IAM_RULES,
    *STORAGE_RULES,
    *NETWORK_RULES,
    *COMPUTE_RULES,
    *LOGGING_RULES,
]

_RULES_BY_ID: dict[str, RuleDefinition] = {rule.rule_id: rule for rule in ALL_RULES}


def get_all_rules() -> list[RuleDefinition]:
    return list(ALL_RULES)


def get_rule_by_id(rule_id: str) -> RuleDefinition | None:
    return _RULES_BY_ID.get(rule_id)


def get_rules_for_resource_type(resource_type: str) -> list[RuleDefinition]:
    return [
        r
        for r in ALL_RULES
        if r.enabled and (r.resource_category == resource_type or r.resource_category == "ALL")
    ]
