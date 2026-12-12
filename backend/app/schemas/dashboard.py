from datetime import datetime
from pydantic import BaseModel


class DashboardSummaryResponse(BaseModel):
    environment_mode: str
    cloud_connection_status: str
    is_simulated_data: bool
    scoring_source: str = "SEEDED"
    total_resources: int
    secure_resources: int
    misconfigured_resources: int
    critical_findings: int
    high_findings: int
    medium_findings: int
    low_findings: int
    open_findings: int
    seeded_open_findings: int = 0
    engine_open_findings: int = 0
    priority_distribution: dict[str, int] = {"P1": 0, "P2": 0, "P3": 0, "P4": 0}
    security_score: float
    last_scan_at: datetime | None
    pending_remediations: int


class SeverityCountPoint(BaseModel):
    severity: str
    count: int


class RiskTrendPoint(BaseModel):
    scan_name: str
    date: str
    risk_score: float
    total_findings: int
    critical_findings: int


class ResourceSecurityOverviewPoint(BaseModel):
    resource_type: str
    label: str
    secure: int
    at_risk: int


class RecentFindingItem(BaseModel):
    id: int
    finding_code: str
    source: str = "SEEDED"
    rule_id: str | None = None
    title: str
    resource_name: str
    resource_type: str
    category: str
    severity: str
    priority: str = "P3"
    priority_rank: int = 3
    risk_score: float
    status: str
    detected_at: datetime


class RecentActivityItem(BaseModel):
    id: str
    activity_type: str
    title: str
    description: str
    actor: str
    status: str
    timestamp: datetime


class DashboardAnalyticsResponse(BaseModel):
    is_simulated_data: bool
    scoring_source: str = "SEEDED"
    priority_distribution: dict[str, int] = {"P1": 0, "P2": 0, "P3": 0, "P4": 0}
    findings_by_severity: list[SeverityCountPoint]
    risk_trend: list[RiskTrendPoint]
    resource_security_overview: list[ResourceSecurityOverviewPoint]
    recent_findings: list[RecentFindingItem]
    recent_activity: list[RecentActivityItem]
