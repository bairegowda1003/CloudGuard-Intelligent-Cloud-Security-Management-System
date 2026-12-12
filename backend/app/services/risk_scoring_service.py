from dataclasses import dataclass
import json
from typing import Any, Literal

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models import CloudResource, ScanRun, SecurityFinding

PriorityLevel = Literal["P1", "P2", "P3", "P4"]

PRIORITY_LABELS: dict[str, str] = {
    "P1": "P1 – Critical",
    "P2": "P2 – High",
    "P3": "P3 – Medium",
    "P4": "P4 – Low",
}

PRIORITY_RANK_MAP: dict[str, int] = {
    "P1": 1,
    "P2": 2,
    "P3": 3,
    "P4": 4,
}


@dataclass(slots=True)
class FindingRiskAssessment:
    base_score: float
    risk_score: float
    priority: PriorityLevel
    priority_rank: int
    priority_label: str
    is_publicly_exposed: bool
    risk_factors: dict[str, Any]
    reasons: list[str]


@dataclass(slots=True)
class ResourceRiskSummary:
    resource_id: int
    risk_score: float
    risk_grade: str
    open_findings_count: int
    highest_priority: PriorityLevel | None
    reasons: list[str]


def _safe_json_dict(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def _detect_public_exposure(
    raw_config: dict[str, Any],
    evidence: dict[str, Any],
    rule_id: str | None,
) -> bool:
    if rule_id in ("STO-001", "NET-001", "NET-002", "NET-003"):
        return True
    if evidence.get("public_access_blocked") is False or raw_config.get("public_access_block") is False:
        return True
    acl = str(raw_config.get("acl", "")).strip().lower()
    if acl in ("public-read", "public-read-write", "authenticated-read"):
        return True
    if evidence.get("public_bucket_policy") is True:
        return True
    if evidence.get("exposed_rules") or evidence.get("broad_or_sensitive_public_rules"):
        return True
    if raw_config.get("public_ip"):
        return True
    return False


def _detect_blast_radius(
    raw_config: dict[str, Any],
    evidence: dict[str, Any],
    rule_id: str | None,
) -> tuple[float, str | None]:
    if rule_id == "IAM-001" or evidence.get("matching_statements"):
        entities = raw_config.get("attached_entities")
        if isinstance(entities, int) and entities >= 2:
            return 0.4, f"Wildcard administrative scope attached to {entities} entities"
        return 0.3, "Wildcard administrative permission scope (*:*)"

    if rule_id == "IAM-003" or evidence.get("excessive_permissions"):
        return 0.4, "Excessive administrative policy grants wide account blast radius"

    if evidence.get("mfa_enabled") is False or evidence.get("mfa_active") is False:
        return 0.2, "Missing MFA control increases credential compromise likelihood"

    age = raw_config.get("access_key_age_days") or evidence.get("access_key_age_days")
    if isinstance(age, (int, float)) and not isinstance(age, bool) and age >= 180:
        return 0.3, f"Access key aged {int(age)} days exceeds 180-day high-risk threshold"

    return 0.0, None


def classify_priority(
    *,
    risk_score: float,
    severity: str,
) -> PriorityLevel:
    """Assign deterministic P1–P4 remediation priority from contextual risk score (0–10)."""
    sev = severity.upper()
    if risk_score >= 9.0 or (sev == "CRITICAL" and risk_score >= 8.5):
        return "P1"
    if risk_score >= 7.0:
        return "P2"
    if risk_score >= 4.0:
        return "P3"
    return "P4"


def evaluate_finding_risk(
    *,
    base_score: float,
    severity: str,
    environment: str,
    raw_config: dict[str, Any],
    evidence: dict[str, Any],
    rule_id: str | None = None,
) -> FindingRiskAssessment:
    """
    Calculate contextual finding risk score (0.0–10.0), P1–P4 priority level,
    and human-readable risk factors as the single source of truth.
    """
    clamped_base = round(min(10.0, max(0.5, float(base_score))), 1)
    adjustments: list[dict[str, Any]] = []
    reasons: list[str] = [f"Base rule score {clamped_base}/10 ({severity.upper()} severity)"]

    env_lower = (environment or "").lower()
    if "production" in env_lower:
        delta_env = 0.5
        reason_env = "Production (Simulated) environment increases operational impact (+0.5)"
        adjustments.append({"factor": "Environment Criticality", "delta": delta_env, "reason": reason_env})
        reasons.append(reason_env)
    elif any(tag in env_lower for tag in ("staging", "dev", "sandbox")):
        delta_env = -0.4
        reason_env = "Non-production Staging/Sandbox environment reduces impact (-0.4)"
        adjustments.append({"factor": "Environment Criticality", "delta": delta_env, "reason": reason_env})
        reasons.append(reason_env)
    else:
        delta_env = 0.0

    is_public = _detect_public_exposure(raw_config, evidence, rule_id)
    delta_exp = 0.0
    if is_public:
        delta_exp = 0.5
        reason_exp = "Direct public internet exposure vector (0.0.0.0/0, public ACL, or public IP) (+0.5)"
        adjustments.append({"factor": "Internet Exposure", "delta": delta_exp, "reason": reason_exp})
        reasons.append(reason_exp)

    delta_blast, blast_reason = _detect_blast_radius(raw_config, evidence, rule_id)
    if delta_blast != 0.0 and blast_reason:
        adjustments.append(
            {
                "factor": "Privilege / Credential Blast Radius",
                "delta": delta_blast,
                "reason": f"{blast_reason} (+{delta_blast:.1f})",
            }
        )
        reasons.append(f"{blast_reason} (+{delta_blast:.1f})")

    effective_score = round(
        min(10.0, max(0.5, clamped_base + delta_env + delta_exp + delta_blast)),
        1,
    )
    priority = classify_priority(risk_score=effective_score, severity=severity)
    priority_rank = PRIORITY_RANK_MAP[priority]
    priority_label = PRIORITY_LABELS[priority]

    risk_factors = {
        "scale": "0-10",
        "base_score": clamped_base,
        "final_score": effective_score,
        "priority": priority,
        "priority_label": priority_label,
        "is_publicly_exposed": is_public,
        "adjustments": adjustments,
        "reasons": reasons,
    }

    return FindingRiskAssessment(
        base_score=clamped_base,
        risk_score=effective_score,
        priority=priority,
        priority_rank=priority_rank,
        priority_label=priority_label,
        is_publicly_exposed=is_public,
        risk_factors=risk_factors,
        reasons=reasons,
    )


def compute_resource_risk_summary(
    resource_id: int,
    active_findings: list[SecurityFinding],
) -> ResourceRiskSummary:
    """
    Aggregate active (OPEN / IN_PROGRESS) findings into a 0–100 Resource Risk Index
    with diminishing multi-finding weighting and readable reasons.
    """
    if not active_findings:
        return ResourceRiskSummary(
            resource_id=resource_id,
            risk_score=0.0,
            risk_grade="LOW",
            open_findings_count=0,
            highest_priority=None,
            reasons=["No active misconfigurations detected under current evaluation source."],
        )

    sorted_findings = sorted(
        active_findings,
        key=lambda f: (f.priority_rank or 3, -float(f.risk_score)),
    )
    scores_desc = sorted((float(f.risk_score) for f in active_findings), reverse=True)

    weighted = scores_desc[0] * 6.5
    for idx, sc in enumerate(scores_desc[1:], start=1):
        weighted += sc * (3.0 / (idx + 1))

    index_score = round(min(100.0, max(0.0, weighted)), 1)
    if index_score >= 75.0:
        grade = "CRITICAL"
    elif index_score >= 50.0:
        grade = "HIGH"
    elif index_score >= 25.0:
        grade = "MEDIUM"
    else:
        grade = "LOW"

    priority_counts = {"P1": 0, "P2": 0, "P3": 0, "P4": 0}
    for f in active_findings:
        p = f.priority if f.priority in priority_counts else "P3"
        priority_counts[p] += 1

    highest_priority: PriorityLevel = sorted_findings[0].priority  # type: ignore[assignment]
    if highest_priority not in PRIORITY_RANK_MAP:
        highest_priority = "P3"

    tier_parts = [f"{cnt} {tier}" for tier, cnt in priority_counts.items() if cnt > 0]
    reasons = [
        f"Active risk driven by {len(active_findings)} open finding(s): {', '.join(tier_parts)}",
        f"Highest finding score: {scores_desc[0]:.1f}/10 ({highest_priority})",
    ]
    if len(active_findings) > 1:
        reasons.append(
            f"Multi-finding compounding exposure adds +{round(index_score - min(100.0, scores_desc[0] * 6.5), 1):.1f} index points"
        )

    return ResourceRiskSummary(
        resource_id=resource_id,
        risk_score=index_score,
        risk_grade=grade,
        open_findings_count=len(active_findings),
        highest_priority=highest_priority,
        reasons=reasons,
    )


def calculate_security_posture_score(resource_risk_scores: list[float]) -> float:
    """
    Compute unified 0–100% Security Posture from evaluated resource risk indexes.
    Zero active resource risk yields 100.0%; remediating findings smoothly improves posture.
    """
    if not resource_risk_scores:
        return 100.0
    mean_risk = sum(resource_risk_scores) / len(resource_risk_scores)
    return round(max(0.0, min(100.0, 100.0 - mean_risk)), 1)


def calculate_scan_risk_index(
    *,
    total_resources: int,
    critical: int,
    high: int,
    medium: int,
    low: int,
) -> float:
    """Normalized 0–100 scan risk index for historical trend visualization without premature saturation."""
    weighted = critical * 10.0 + high * 6.0 + medium * 3.0 + low * 1.0
    denom = max(1, total_resources)
    return round(min(100.0, (weighted / denom) * 10.0), 1)


def get_authoritative_finding_source(db: Session) -> Literal["ENGINE", "SEEDED"]:
    """
    Keep ENGINE and SEEDED findings separate:
    Once at least one COMPLETED ASSESSMENT_ENGINE scan exists, ENGINE findings serve
    as the authoritative posture source; otherwise fall back to SEEDED demo data.
    """
    completed_engine_scan = (
        db.query(ScanRun.id)
        .filter(
            ScanRun.scan_source == "ASSESSMENT_ENGINE",
            ScanRun.scan_status == "COMPLETED",
        )
        .first()
    )
    return "ENGINE" if completed_engine_scan else "SEEDED"


def recalculate_all_resource_risk_scores(
    db: Session,
    *,
    source: str | None = None,
) -> dict[int, ResourceRiskSummary]:
    """
    Recompute and persist Resource Risk Index (0–100) and risk factors on all CloudResource rows
    using the authoritative finding source (ENGINE when assessments exist, else SEEDED).
    """
    auth_source = source or get_authoritative_finding_source(db)
    resources = db.query(CloudResource).order_by(CloudResource.id.asc()).all()
    open_rows = (
        db.query(SecurityFinding)
        .filter(
            SecurityFinding.source == auth_source,
            SecurityFinding.status.in_(("OPEN", "IN_PROGRESS")),
        )
        .all()
    )

    by_resource: dict[int, list[SecurityFinding]] = {}
    for row in open_rows:
        by_resource.setdefault(row.resource_id, []).append(row)

    summaries: dict[int, ResourceRiskSummary] = {}
    for res in resources:
        summary = compute_resource_risk_summary(res.id, by_resource.get(res.id, []))
        res.risk_score = summary.risk_score
        res.risk_factors_json = json.dumps(
            {
                "scale": "0-100",
                "scoring_source": auth_source,
                "risk_score": summary.risk_score,
                "risk_grade": summary.risk_grade,
                "open_findings_count": summary.open_findings_count,
                "highest_priority": summary.highest_priority,
                "reasons": summary.reasons,
            }
        )
        summaries[res.id] = summary
    return summaries


def backfill_finding_risk_metadata(db: Session) -> int:
    """
    Safely upgrade existing findings (without deleting or changing status/IDs/codes)
    with P5 contextual risk scores, P1–P4 priorities, and risk factor reasons,
    then refresh per-resource risk scores.
    """
    findings = (
        db.query(SecurityFinding)
        .options(joinedload(SecurityFinding.resource))
        .all()
    )
    updated = 0
    for f in findings:
        res = f.resource
        raw_cfg = _safe_json_dict(res.configuration_json if res else "{}")
        ev = _safe_json_dict(f.evidence_json)
        existing_factors = _safe_json_dict(f.risk_factors_json)
        base_score = existing_factors.get("base_score")
        if not isinstance(base_score, (int, float)) or isinstance(base_score, bool):
            base_score = float(f.risk_score)
        env = res.environment if res else "Simulation"
        assessment = evaluate_finding_risk(
            base_score=float(base_score),
            severity=f.severity,
            environment=env,
            raw_config=raw_cfg,
            evidence=ev,
            rule_id=f.rule_id,
        )
        f.risk_score = assessment.risk_score
        f.priority = assessment.priority
        f.priority_rank = assessment.priority_rank
        f.risk_factors_json = json.dumps(assessment.risk_factors)
        updated += 1

    recalculate_all_resource_risk_scores(db)
    db.commit()
    return updated


def get_posture_metrics(
    db: Session,
    *,
    source: Literal["ENGINE", "SEEDED"] | None = None,
) -> dict[str, Any]:
    """Unified posture, priority, and severity metrics computed from one source (no double-counting)."""
    auth_source = source or get_authoritative_finding_source(db)
    resources = db.query(CloudResource).order_by(CloudResource.id.asc()).all()
    open_findings = (
        db.query(SecurityFinding)
        .filter(
            SecurityFinding.source == auth_source,
            SecurityFinding.status.in_(("OPEN", "IN_PROGRESS")),
        )
        .all()
    )

    sev_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    pri_counts = {"P1": 0, "P2": 0, "P3": 0, "P4": 0}
    by_res: dict[int, list[SecurityFinding]] = {}
    for f in open_findings:
        sev_counts[f.severity] = sev_counts.get(f.severity, 0) + 1
        p = f.priority if f.priority in pri_counts else "P3"
        pri_counts[p] += 1
        by_res.setdefault(f.resource_id, []).append(f)

    resource_risk_scores: list[float] = []
    for res in resources:
        res_summary = compute_resource_risk_summary(res.id, by_res.get(res.id, []))
        resource_risk_scores.append(res_summary.risk_score)

    posture_score = calculate_security_posture_score(resource_risk_scores)

    seeded_open = (
        db.query(func.count(SecurityFinding.id))
        .filter(
            SecurityFinding.source == "SEEDED",
            SecurityFinding.status.in_(("OPEN", "IN_PROGRESS")),
        )
        .scalar()
        or 0
    )
    engine_open = (
        db.query(func.count(SecurityFinding.id))
        .filter(
            SecurityFinding.source == "ENGINE",
            SecurityFinding.status.in_(("OPEN", "IN_PROGRESS")),
        )
        .scalar()
        or 0
    )

    return {
        "scoring_source": auth_source,
        "total_resources": len(resources),
        "open_findings": len(open_findings),
        "seeded_open_findings": seeded_open,
        "engine_open_findings": engine_open,
        "severity_counts": sev_counts,
        "priority_counts": pri_counts,
        "security_score": posture_score,
        "average_resource_risk": round(
            sum(resource_risk_scores) / max(1, len(resource_risk_scores)), 1
        ),
    }
