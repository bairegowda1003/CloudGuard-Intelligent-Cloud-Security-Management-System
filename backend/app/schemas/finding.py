from datetime import datetime
from typing import Any
from pydantic import BaseModel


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
    risk_score: float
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
