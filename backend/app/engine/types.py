from dataclasses import dataclass, field
from typing import Any, Callable, Literal

RuleOutcome = Literal["FAIL", "PASS", "NOT_ASSESSED"]
SUPPORTED_RESOURCE_TYPES = (
    "S3_BUCKET",
    "IAM_USER",
    "IAM_POLICY",
    "EC2_INSTANCE",
    "SECURITY_GROUP",
)


@dataclass(slots=True)
class NormalizedResource:
    resource_id: int
    resource_name: str
    resource_type: str
    resource_identifier: str
    region: str
    environment: str
    is_valid: bool
    validation_errors: list[str] = field(default_factory=list)
    raw_config: dict[str, Any] = field(default_factory=dict)
    normalized: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RuleEvaluationResult:
    rule_id: str
    rule_name: str
    resource_category: str
    category: str
    severity: str
    risk_score: float
    status: RuleOutcome
    title: str
    description: str
    evidence: dict[str, Any]
    recommendation: str


@dataclass(slots=True)
class RuleDefinition:
    rule_id: str
    rule_name: str
    resource_category: str
    category: str
    severity: str
    risk_score: float
    description: str
    recommendation: str
    enabled: bool
    evaluator: Callable[[NormalizedResource], RuleEvaluationResult]
