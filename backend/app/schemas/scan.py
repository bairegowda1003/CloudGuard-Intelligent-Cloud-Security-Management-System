from datetime import datetime
from pydantic import BaseModel


class ScanRunOut(BaseModel):
    id: int
    cloud_account_id: int
    account_name: str
    scan_name: str
    scan_type: str
    scan_status: str
    total_resources: int
    total_findings: int
    critical_findings: int
    high_findings: int
    medium_findings: int
    low_findings: int
    started_at: datetime
    completed_at: datetime | None
    is_simulated: bool = True


class ScanFindingSummaryOut(BaseModel):
    id: int
    finding_code: str
    title: str
    resource_name: str
    category: str
    severity: str
    risk_score: float
    status: str
    detected_at: datetime


class ScanRunDetailOut(ScanRunOut):
    account_identifier: str
    region: str
    environment_type: str
    duration_seconds: int | None
    findings: list[ScanFindingSummaryOut]
