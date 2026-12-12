from datetime import datetime
from pydantic import BaseModel


class ReportResourceTypeSummary(BaseModel):
    resource_type: str
    total: int
    secure: int
    misconfigured: int


class ReportSeveritySummary(BaseModel):
    total: int
    open: int
    in_progress: int
    resolved: int
    accepted_risk: int
    critical: int
    high: int
    medium: int
    low: int


class ReportRemediationSummary(BaseModel):
    total: int
    pending: int
    approved_awaiting: int
    completed_simulated: int
    rejected: int


class ReportResourceRow(BaseModel):
    id: int
    resource_name: str
    resource_type: str
    resource_identifier: str
    region: str
    environment: str
    security_status: str
    updated_at: datetime


class ReportFindingRow(BaseModel):
    finding_code: str
    title: str
    resource_name: str
    resource_type: str
    category: str
    severity: str
    risk_score: float
    status: str
    recommendation: str
    detected_at: datetime


class ReportRemediationRow(BaseModel):
    id: int
    finding_code: str
    finding_severity: str
    resource_name: str
    proposed_action: str
    approval_status: str
    execution_status: str
    approved_by_name: str | None
    execution_result: str | None
    created_at: datetime


class ReportComplianceFrameworkSummary(BaseModel):
    framework_code: str
    framework_name: str
    short_name: str
    version: str
    coverage_note: str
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


class ReportComplianceControlRow(BaseModel):
    framework_code: str
    framework_name: str
    control_id: str
    domain: str
    title: str
    severity: str
    status: str
    mapped_rules: list[str]
    assessed_checks: int
    passed_checks: int
    failed_checks: int
    not_assessed_checks: int
    check_pass_rate: float


class ReportComplianceSummary(BaseModel):
    compliance_notice: str
    scan_name: str | None
    assessed_at: datetime | None
    has_persisted_results: bool
    seeded_findings_excluded: int
    overall_compliance_percentage: float
    overall_coverage_percentage: float
    total_controls: int
    assessed_controls: int
    compliant_controls: int
    non_compliant_controls: int
    not_assessed_controls: int
    frameworks: list[ReportComplianceFrameworkSummary]
    controls: list[ReportComplianceControlRow]


class ReportsOverviewResponse(BaseModel):
    generated_at: datetime
    generated_by: str
    environment_mode: str
    cloud_connection_status: str
    is_simulated: bool = True
    security_score: float
    total_resources: int
    secure_resources: int
    misconfigured_resources: int
    total_scans: int
    latest_scan_name: str | None
    latest_scan_at: datetime | None
    resource_breakdown: list[ReportResourceTypeSummary]
    finding_summary: ReportSeveritySummary
    remediation_summary: ReportRemediationSummary
    resources: list[ReportResourceRow]
    findings: list[ReportFindingRow]
    remediations: list[ReportRemediationRow]
    compliance_summary: ReportComplianceSummary | None = None
