from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field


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


class RemediationDecisionRequest(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]
    comment: str | None = Field(default=None, max_length=500)


class RemediationApplySimulationRequest(BaseModel):
    confirm_simulation: bool = True
    note: str | None = Field(default=None, max_length=500)
