from datetime import datetime
from typing import Any
from pydantic import BaseModel


class RemediationActionOut(BaseModel):
    id: int
    finding_id: int
    finding_code: str
    finding_title: str
    finding_severity: str
    resource_name: str
    resource_type: str
    proposed_action: str
    action_details: dict[str, Any]
    approval_status: str
    approved_by_name: str | None
    approved_at: datetime | None
    execution_status: str
    executed_at: datetime | None
    execution_result: str | None
    created_at: datetime
    is_preview_only: bool = True
