from datetime import datetime
from typing import Any
from pydantic import BaseModel


class ScanRunOut(BaseModel):
    id: int
    cloud_account_id: int
    account_name: str
    scan_name: str
    scan_type: str
    scan_source: str = "SEEDED"
    scan_status: str
    total_resources: int
    total_rules_evaluated: int = 0
    total_findings: int
    critical_findings: int
    high_findings: int
    medium_findings: int
    low_findings: int
    new_findings_count: int = 0
    updated_findings_count: int = 0
    resolved_findings_count: int = 0
    not_assessed_count: int = 0
    error_message: str | None = None
    started_at: datetime
    completed_at: datetime | None
    is_simulated: bool = True
    environment_notice: str = "LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION"


class ScanFindingSummaryOut(BaseModel):
    id: int
    finding_code: str
    source: str = "SEEDED"
    rule_id: str | None = None
    event_type: str | None = None
    title: str
    resource_name: str
    resource_type: str = "UNKNOWN"
    category: str
    severity: str
    risk_score: float
    status: str
    detected_at: datetime
    last_detected_at: datetime | None = None
    resolved_at: datetime | None = None


class ScanRunDetailOut(ScanRunOut):
    account_identifier: str
    region: str
    environment_type: str
    duration_seconds: int | None
    summary: dict[str, Any] = {}
    findings: list[ScanFindingSummaryOut]


class AssessmentStartRequest(BaseModel):
    resource_type: str | None = None
    cloud_account_id: int | None = None


class AssessmentRunResponse(ScanRunOut):
    summary: dict[str, Any] = {}
