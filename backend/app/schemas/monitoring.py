from datetime import datetime
from typing import Any
from pydantic import BaseModel


class MonitoringScanSummaryOut(BaseModel):
    id: int
    scan_name: str
    scan_type: str
    scan_source: str
    scan_status: str
    started_at: datetime
    completed_at: datetime | None
    total_resources: int
    total_findings: int


class MonitoringAlertSummaryOut(BaseModel):
    total: int
    critical: int
    high: int
    warning: int
    info: int


class MonitoringTrendPointOut(BaseModel):
    scan_id: int
    scan_name: str
    scan_source: str
    scan_status: str
    timestamp: datetime
    date: str
    security_posture: float
    risk_index: float
    compliance_percentage: float | None = None
    total_resources: int
    total_findings: int
    critical_findings: int


class MonitoringSystemTelemetryOut(BaseModel):
    api_status: str
    database_connected: bool
    database_engine: str
    alembic_revision: str
    rules_registered: int
    environment_mode: str
    cloud_connection_status: str
    table_counts: dict[str, int]


class MonitoringOverviewOut(BaseModel):
    environment_notice: str
    environment_mode: str
    cloud_connection_status: str
    is_simulated: bool = True
    scoring_source: str
    security_posture: float
    risk_index: float
    average_resource_risk: float
    open_findings_count: int
    open_critical_findings: int
    open_high_findings: int
    open_medium_findings: int
    open_low_findings: int
    priority_distribution: dict[str, int]
    pending_remediations_count: int
    compliance_percentage: float
    compliance_assessed_controls: int
    compliance_total_controls: int
    latest_scan: MonitoringScanSummaryOut | None
    alert_summary: MonitoringAlertSummaryOut
    historical_trends: list[MonitoringTrendPointOut]
    system_telemetry: MonitoringSystemTelemetryOut


class MonitoringEventOut(BaseModel):
    event_id: str
    event_source: str
    event_type: str
    severity: str
    category: str
    title: str
    description: str
    actor: str
    resource_id: int | None = None
    resource_name: str | None = None
    entity_type: str
    entity_id: str
    details: dict[str, Any]
    timestamp: datetime
    is_simulated: bool = True


class MonitoringEventsResponseOut(BaseModel):
    environment_notice: str
    include_redetected: bool
    items: list[MonitoringEventOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class MonitoringAlertOut(BaseModel):
    alert_id: str
    severity: str
    category: str
    source: str
    title: str
    description: str
    resource_id: int | None = None
    resource_name: str | None = None
    entity_code: str
    route: str
    timestamp: datetime
    is_simulated: bool = True


class MonitoringAlertsResponseOut(BaseModel):
    environment_notice: str
    summary: MonitoringAlertSummaryOut
    total: int
    alerts: list[MonitoringAlertOut]


class ResourceTimelineEventOut(BaseModel):
    event_id: str
    event_type: str
    category: str
    severity: str
    title: str
    description: str
    actor: str
    details: dict[str, Any]
    timestamp: datetime


class ResourceTimelineResponseOut(BaseModel):
    environment_notice: str
    resource_id: int
    resource_name: str
    resource_type: str
    security_status: str
    risk_score: float
    total_events: int
    events: list[ResourceTimelineEventOut]
