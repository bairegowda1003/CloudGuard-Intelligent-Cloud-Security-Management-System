from datetime import datetime
from pydantic import BaseModel


class RuleCatalogueItemOut(BaseModel):
    rule_id: str
    rule_name: str
    resource_category: str
    category: str
    severity: str
    risk_score: float
    description: str
    recommendation: str
    enabled: bool


class AssessmentRulesResponse(BaseModel):
    environment_notice: str = "LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION"
    total_rules: int
    rules: list[RuleCatalogueItemOut]


class AssessmentSummaryOut(BaseModel):
    has_assessment: bool
    environment_notice: str
    latest_scan_id: int | None
    latest_scan_name: str | None
    latest_status: str | None
    last_assessed_at: datetime | None
    resources_evaluated: int
    rules_evaluated: int
    rules_registered: int
    total_detected_in_latest_scan: int
    new_findings_count: int
    updated_findings_count: int
    resolved_findings_count: int
    not_assessed_count: int
    engine_open_findings: int
    engine_resolved_findings: int
    seeded_findings_total: int
    severity_distribution: dict[str, int]
    priority_distribution: dict[str, int] = {"P1": 0, "P2": 0, "P3": 0, "P4": 0}
    engine_posture_score: float | None
    error_message: str | None = None
