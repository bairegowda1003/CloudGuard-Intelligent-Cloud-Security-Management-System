from datetime import datetime
from typing import Any
from pydantic import BaseModel

from app.schemas.remediation import RemediationGuidanceOut


class SecurityFindingOut(BaseModel):
    id: int
    scan_run_id: int
    resource_id: int
    resource_name: str
    resource_type: str
    resource_region: str
    finding_code: str
    source: str = "SEEDED"
    rule_id: str | None = None
    title: str
    category: str
    severity: str
    priority: str = "P3"
    priority_rank: int = 3
    priority_label: str = "P3 – Medium"
    risk_score: float
    risk_factors: dict[str, Any] = {}
    risk_reasons: list[str] = []
    status: str
    recommendation: str
    detected_at: datetime
    last_detected_at: datetime | None = None
    resolved_at: datetime | None
    is_simulated: bool = True
    environment_notice: str = "LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION"


class SecurityFindingDetailOut(SecurityFindingOut):
    description: str
    evidence: dict[str, Any]
    scan_name: str
    remediation_actions: list[dict[str, Any]]
    guidance: RemediationGuidanceOut | None = None
