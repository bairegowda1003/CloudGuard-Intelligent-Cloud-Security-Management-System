from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field


class RemediationComplianceRefOut(BaseModel):
    framework_code: str
    framework_name: str
    control_id: str
    title: str


class RemediationGuidanceOut(BaseModel):
    rule_id: str | None = None
    guidance_title: str
    why_it_matters: str
    security_impact: str
    steps: list[str]
    current_configuration: dict[str, Any]
    recommended_configuration: dict[str, Any]
    operational_impact: str
    expected_outcome: str
    related_compliance_controls: list[RemediationComplianceRefOut]
    priority: str
    priority_label: str
    risk_score: float
    is_already_compliant: bool = False
    can_edit_simulated_config: bool = False
    config_edit_mode: str = "GUIDANCE_ONLY"
    simulation_notice: str


class RemediationActionOut(BaseModel):
    id: int
    finding_id: int
    finding_code: str
    finding_title: str
    finding_severity: str
    finding_source: str = "SEEDED"
    rule_id: str | None = None
    finding_priority: str = "P3"
    finding_risk_score: float = 0.0
    finding_status: str = "OPEN"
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
    guidance: RemediationGuidanceOut | None = None


class RemediationProposeRequest(BaseModel):
    finding_id: int = Field(..., ge=1)
    note: str | None = Field(default=None, max_length=500)


class RemediationDecisionRequest(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]
    comment: str | None = Field(default=None, max_length=500)


class RemediationApplySimulationRequest(BaseModel):
    confirm_simulation: bool = True
    note: str | None = Field(default=None, max_length=500)
