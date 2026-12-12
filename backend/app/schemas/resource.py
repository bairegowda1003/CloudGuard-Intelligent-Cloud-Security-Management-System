from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, StrictBool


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
    risk_score: float = 0.0
    risk_grade: str = "LOW"
    highest_priority: str | None = None
    risk_reasons: list[str] = []
    created_at: datetime
    updated_at: datetime
    is_simulated: bool = True


class CloudResourceDetailOut(CloudResourceOut):
    configuration: dict[str, Any]
    configuration_valid: bool = True
    validation_errors: list[str] = []
    environment_notice: str = "LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION"
    findings: list[dict[str, Any]]


class S3BucketConfigUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    simulated: Literal[True] = True
    public_access_block: StrictBool
    acl: Literal["private", "public-read"]
    encryption: Literal["NONE", "AES256", "AWS_KMS"]
    versioning: Literal["Enabled", "Suspended"]
    server_access_logging: StrictBool


class SimulatedResourceConfigUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    configuration: dict[str, Any]
