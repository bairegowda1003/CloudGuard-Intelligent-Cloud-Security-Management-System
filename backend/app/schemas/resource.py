from datetime import datetime
from typing import Any
from pydantic import BaseModel


class CloudResourceOut(BaseModel):
    id: int
    cloud_account_id: int
    account_name: str
    provider: str
    resource_name: str
    resource_type: str
    resource_identifier: str
    region: str
    environment: str
    security_status: str
    open_findings_count: int
    created_at: datetime
    updated_at: datetime
    is_simulated: bool = True


class CloudResourceDetailOut(CloudResourceOut):
    configuration: dict[str, Any]
    configuration_valid: bool = True
    validation_errors: list[str] = []
    environment_notice: str = "LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION"
    findings: list[dict[str, Any]]
