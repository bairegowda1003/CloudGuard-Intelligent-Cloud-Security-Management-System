from app.engine.rules.helpers import build_rule_result, not_assessed_missing
from app.engine.types import NormalizedResource, RuleDefinition, RuleEvaluationResult

_PUBLIC_ACLS = {"public-read", "public-read-write", "authenticated-read"}


def evaluate_sto_001(resource: NormalizedResource) -> RuleEvaluationResult:
    pab = resource.normalized.get("public_access_blocked")
    acl = resource.normalized.get("acl")
    public_policy = resource.normalized.get("public_bucket_policy")

    if pab is None and acl is None and not public_policy:
        return not_assessed_missing(STO_001_RULE, resource, "public_access_blocked")

    is_public_acl = acl in _PUBLIC_ACLS if isinstance(acl, str) else False
    if pab is False or is_public_acl or public_policy:
        return build_rule_result(
            STO_001_RULE,
            "FAIL",
            title="Storage bucket allows public access",
            description=(
                f"Simulated S3 bucket '{resource.resource_name}' exposes public read/write "
                "access due to disabled Block Public Access, public ACL, or open bucket policy."
            ),
            evidence={
                "rule_id": "STO-001",
                "simulated_environment": "LOCAL_SIMULATION",
                "public_access_blocked": pab,
                "acl": acl,
                "public_bucket_policy": bool(public_policy),
            },
        )

    return build_rule_result(
        STO_001_RULE,
        "PASS",
        title="Storage bucket enforces public access block",
        description=f"Simulated S3 bucket '{resource.resource_name}' blocks public access.",
        evidence={"rule_id": "STO-001", "simulated_environment": "LOCAL_SIMULATION", "public_access_blocked": True},
    )


def evaluate_sto_002(resource: NormalizedResource) -> RuleEvaluationResult:
    encryption = resource.normalized.get("encryption_enabled")
    if encryption is None:
        return not_assessed_missing(STO_002_RULE, resource, "encryption_enabled")

    if encryption is False:
        return build_rule_result(
            STO_002_RULE,
            "FAIL",
            title="Storage bucket default server-side encryption disabled",
            description=(
                f"Simulated S3 bucket '{resource.resource_name}' does not enforce default "
                "server-side encryption (SSE-AES256 or SSE-KMS)."
            ),
            evidence={
                "rule_id": "STO-002",
                "simulated_environment": "LOCAL_SIMULATION",
                "encryption_enabled": False,
                "raw_encryption": resource.raw_config.get("encryption"),
            },
        )

    return build_rule_result(
        STO_002_RULE,
        "PASS",
        title="Storage bucket encryption enabled",
        description=f"Simulated S3 bucket '{resource.resource_name}' enforces encryption at rest.",
        evidence={"rule_id": "STO-002", "simulated_environment": "LOCAL_SIMULATION", "encryption_enabled": True},
    )


def evaluate_sto_003(resource: NormalizedResource) -> RuleEvaluationResult:
    versioning = resource.normalized.get("versioning_enabled")
    if versioning is None:
        return not_assessed_missing(STO_003_RULE, resource, "versioning_enabled")

    if versioning is False:
        return build_rule_result(
            STO_003_RULE,
            "FAIL",
            title="Storage bucket object versioning disabled",
            description=(
                f"Simulated S3 bucket '{resource.resource_name}' has object versioning disabled "
                "or suspended, reducing accidental deletion/overwrite recovery."
            ),
            evidence={
                "rule_id": "STO-003",
                "simulated_environment": "LOCAL_SIMULATION",
                "versioning_enabled": False,
                "raw_versioning": resource.raw_config.get("versioning"),
            },
        )

    return build_rule_result(
        STO_003_RULE,
        "PASS",
        title="Storage bucket object versioning enabled",
        description=f"Simulated S3 bucket '{resource.resource_name}' has versioning enabled.",
        evidence={"rule_id": "STO-003", "simulated_environment": "LOCAL_SIMULATION", "versioning_enabled": True},
    )


def evaluate_sto_004(resource: NormalizedResource) -> RuleEvaluationResult:
    logging_enabled = resource.normalized.get("access_logging_enabled")
    if logging_enabled is None:
        return not_assessed_missing(STO_004_RULE, resource, "access_logging_enabled")

    if logging_enabled is False:
        return build_rule_result(
            STO_004_RULE,
            "FAIL",
            title="Storage bucket server access logging disabled",
            description=(
                f"Simulated S3 bucket '{resource.resource_name}' does not emit server access "
                "logs for object-level access telemetry."
            ),
            evidence={
                "rule_id": "STO-004",
                "simulated_environment": "LOCAL_SIMULATION",
                "access_logging_enabled": False,
            },
        )

    return build_rule_result(
        STO_004_RULE,
        "PASS",
        title="Storage bucket access logging enabled",
        description=f"Simulated S3 bucket '{resource.resource_name}' records server access logs.",
        evidence={"rule_id": "STO-004", "simulated_environment": "LOCAL_SIMULATION", "access_logging_enabled": True},
    )


STO_001_RULE = RuleDefinition(
    rule_id="STO-001",
    rule_name="Public Storage Bucket Exposure",
    resource_category="S3_BUCKET",
    category="Storage Security",
    severity="CRITICAL",
    risk_score=9.6,
    description="Detects S3 buckets with public access blocks disabled, public ACLs, or wildcard bucket policies.",
    recommendation="Enable all S3 Block Public Access settings, enforce private ACLs, and restrict bucket policies.",
    enabled=True,
    evaluator=evaluate_sto_001,
)

STO_002_RULE = RuleDefinition(
    rule_id="STO-002",
    rule_name="Storage Bucket Encryption at Rest",
    resource_category="S3_BUCKET",
    category="Data Protection",
    severity="HIGH",
    risk_score=7.9,
    description="Detects S3 buckets without default server-side encryption enabled.",
    recommendation="Configure default bucket encryption using SSE-KMS (customer-managed key) or SSE-S3.",
    enabled=True,
    evaluator=evaluate_sto_002,
)

STO_003_RULE = RuleDefinition(
    rule_id="STO-003",
    rule_name="Storage Bucket Object Versioning",
    resource_category="S3_BUCKET",
    category="Storage Security",
    severity="LOW",
    risk_score=3.4,
    description="Detects S3 buckets with object versioning disabled or suspended.",
    recommendation="Enable object versioning with lifecycle rules for noncurrent object retention.",
    enabled=True,
    evaluator=evaluate_sto_003,
)

STO_004_RULE = RuleDefinition(
    rule_id="STO-004",
    rule_name="Storage Bucket Access Logging",
    resource_category="S3_BUCKET",
    category="Logging & Monitoring",
    severity="MEDIUM",
    risk_score=5.8,
    description="Detects S3 buckets without server access logging enabled.",
    recommendation="Enable S3 server access logging to a dedicated audit log bucket.",
    enabled=True,
    evaluator=evaluate_sto_004,
)

STORAGE_RULES = [STO_001_RULE, STO_002_RULE, STO_003_RULE, STO_004_RULE]
