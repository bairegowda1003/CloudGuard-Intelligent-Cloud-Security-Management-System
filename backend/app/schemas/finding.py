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
    title: str
    category: str
    severity: str
    risk_score: float
    status: str
    recommendation: str
    detected_at: datetime
    resolved_at: datetime | None
    is_simulated: bool = True


class SecurityFindingDetailOut(SecurityFindingOut):
    description: str
    evidence: dict[str, Any]
    scan_name: str
    remediation_actions: list[dict[str, Any]]
