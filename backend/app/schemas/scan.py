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
