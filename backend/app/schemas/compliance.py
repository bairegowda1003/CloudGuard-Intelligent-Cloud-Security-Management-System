from datetime import datetime
from typing import Any
from pydantic import BaseModel


class ComplianceScanOptionOut(BaseModel):
    id: int
    scan_name: str
    started_at: datetime
    completed_at: datetime | None
    has_persisted_results: bool
    persisted_checks_count: int


class ComplianceFrameworkSummaryOut(BaseModel):
    framework_code: str
    framework_name: str
    short_name: str
    version: str
    description: str
    coverage_note: str
    is_partial_coverage: bool = True
    is_simulated: bool = True
    total_controls: int
    assessed_controls: int
    compliant_controls: int
    non_compliant_controls: int
    not_assessed_controls: int
    compliance_percentage: float
    coverage_percentage: float
    passed_checks: int
    failed_checks: int
    not_assessed_checks: int


class ComplianceOverviewOut(BaseModel):
    compliance_notice: str
    environment_notice: str
    is_partial_coverage: bool = True
    is_simulated: bool = True
    seeded_findings_excluded: int
    scan_id: int | None
    scan_name: str | None
    assessed_at: datetime | None
    has_persisted_results: bool
    data_mode: str
    overall_compliance_percentage: float
    overall_coverage_percentage: float
    total_controls: int
    assessed_controls: int
    compliant_controls: int
    non_compliant_controls: int
    not_assessed_controls: int
    total_rule_checks: int
    frameworks: list[ComplianceFrameworkSummaryOut]
    available_scans: list[ComplianceScanOptionOut]


class ComplianceMappedRuleOut(BaseModel):
    rule_id: str
    rule_name: str


class ComplianceResourceCheckOut(BaseModel):
    resource_id: int
    resource_name: str
    resource_type: str
    region: str
    environment: str
    rule_id: str
    category: str
    severity: str
    status: str
    title: str
    description: str
    evidence: dict[str, Any]
    assessed_at: datetime | None
    finding_code: str | None = None
    finding_status: str | None = None
    finding_priority: str | None = None


class ComplianceControlOut(BaseModel):
    control_id: str
    framework_code: str
    domain: str
    title: str
    description: str
    severity: str
    mapped_rules: list[ComplianceMappedRuleOut]
    resource_types: list[str]
    status: str
    total_checks: int
    assessed_checks: int
    passed_checks: int
    failed_checks: int
    not_assessed_checks: int
    check_pass_rate: float
    resource_checks: list[ComplianceResourceCheckOut]


class ComplianceFrameworkDetailOut(BaseModel):
    compliance_notice: str
    environment_notice: str
    scan_id: int | None
    scan_name: str | None
    assessed_at: datetime | None
    has_persisted_results: bool
    data_mode: str
    framework: ComplianceFrameworkSummaryOut
    total_controls_matched: int
    controls: list[ComplianceControlOut]
