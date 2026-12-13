export type Severity = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
export type PriorityLevel = "P1" | "P2" | "P3" | "P4";
export type FindingStatus = "OPEN" | "IN_PROGRESS" | "RESOLVED" | "ACCEPTED_RISK";
export type ResourceType =
  | "S3_BUCKET"
  | "IAM_USER"
  | "IAM_POLICY"
  | "EC2_INSTANCE"
  | "SECURITY_GROUP";

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface HealthStatus {
  status: string;
  service: string;
  version: string;
  environment_mode: string;
  cloud_connection: string;
  database_connected: boolean;
  phase: string;
}

export interface DemoUser {
  id: number;
  full_name: string;
  email: string;
  role: string;
  environment_mode: string;
  is_demo: boolean;
}

export interface AuthLoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: DemoUser;
}

export interface LogoutResponse {
  detail: string;
}

export interface DashboardSummary {
  environment_mode: string;
  cloud_connection_status: string;
  is_simulated_data: boolean;
  scoring_source?: "ENGINE" | "SEEDED";
  total_resources: number;
  secure_resources: number;
  misconfigured_resources: number;
  critical_findings: number;
  high_findings: number;
  medium_findings: number;
  low_findings: number;
  open_findings: number;
  seeded_open_findings?: number;
  engine_open_findings?: number;
  priority_distribution?: Record<PriorityLevel, number>;
  security_score: number;
  last_scan_at: string | null;
  pending_remediations: number;
}

export interface SeverityCountPoint {
  severity: Severity;
  count: number;
}

export interface RiskTrendPoint {
  scan_name: string;
  date: string;
  risk_score: number;
  total_findings: number;
  critical_findings: number;
}

export interface ResourceSecurityOverviewPoint {
  resource_type: ResourceType;
  label: string;
  secure: number;
  at_risk: number;
}

export interface RecentFindingItem {
  id: number;
  finding_code: string;
  source?: "SEEDED" | "ENGINE";
  rule_id?: string | null;
  title: string;
  resource_name: string;
  resource_type: ResourceType;
  category: string;
  severity: Severity;
  priority?: PriorityLevel;
  priority_rank?: number;
  risk_score: number;
  status: FindingStatus;
  detected_at: string;
}

export interface RecentActivityItem {
  id: string;
  activity_type: string;
  title: string;
  description: string;
  actor: string;
  status: string;
  timestamp: string;
}

export interface DashboardAnalytics {
  is_simulated_data: boolean;
  scoring_source?: "ENGINE" | "SEEDED";
  priority_distribution?: Record<PriorityLevel, number>;
  findings_by_severity: SeverityCountPoint[];
  risk_trend: RiskTrendPoint[];
  resource_security_overview: ResourceSecurityOverviewPoint[];
  recent_findings: RecentFindingItem[];
  recent_activity: RecentActivityItem[];
}

export interface CloudResource {
  id: number;
  cloud_account_id: number;
  account_name: string;
  provider: string;
  resource_name: string;
  resource_type: ResourceType;
  resource_identifier: string;
  region: string;
  environment: string;
  security_status: string;
  open_findings_count: number;
  risk_score?: number;
  risk_grade?: string;
  highest_priority?: PriorityLevel | null;
  risk_reasons?: string[];
  created_at: string;
  updated_at: string;
  is_simulated: boolean;
}

export interface S3BucketEditableConfig {
  simulated: true;
  public_access_block: boolean;
  acl: "private" | "public-read";
  encryption: "NONE" | "AES256" | "AWS_KMS";
  versioning: "Enabled" | "Suspended";
  server_access_logging: boolean;
}

export interface CloudResourceDetail extends CloudResource {
  configuration: Record<string, unknown>;
  configuration_valid: boolean;
  validation_errors: string[];
  environment_notice?: string;
  findings: Array<{
    id: number;
    finding_code: string;
    source?: "SEEDED" | "ENGINE";
    rule_id?: string | null;
    title: string;
    severity: Severity;
    priority?: PriorityLevel;
    status: FindingStatus;
    risk_score: number;
    detected_at: string;
  }>;
}

export interface SecurityFinding {
  id: number;
  scan_run_id: number;
  resource_id: number;
  resource_name: string;
  resource_type: ResourceType;
  resource_region: string;
  finding_code: string;
  source: "SEEDED" | "ENGINE";
  rule_id: string | null;
  title: string;
  category: string;
  severity: Severity;
  priority?: PriorityLevel;
  priority_rank?: number;
  priority_label?: string;
  risk_score: number;
  risk_factors?: {
    scale?: string;
    base_score?: number;
    final_score?: number;
    priority?: PriorityLevel;
    priority_label?: string;
    is_publicly_exposed?: boolean;
    adjustments?: Array<{ factor: string; delta: number; reason: string }>;
    reasons?: string[];
  };
  risk_reasons?: string[];
  status: FindingStatus;
  recommendation: string;
  detected_at: string;
  last_detected_at: string | null;
  resolved_at: string | null;
  is_simulated: boolean;
  environment_notice?: string;
}

export interface SecurityFindingDetail extends SecurityFinding {
  description: string;
  evidence: Record<string, unknown>;
  scan_name: string;
  remediation_actions: Array<{
    id: number;
    proposed_action: string;
    approval_status: string;
    execution_status: string;
    created_at: string;
  }>;
  guidance?: RemediationGuidance | null;
}

export interface ScanRun {
  id: number;
  cloud_account_id: number;
  account_name: string;
  scan_name: string;
  scan_type: string;
  scan_source: "SEEDED" | "ASSESSMENT_ENGINE";
  scan_status: string;
  total_resources: number;
  total_rules_evaluated: number;
  total_findings: number;
  critical_findings: number;
  high_findings: number;
  medium_findings: number;
  low_findings: number;
  new_findings_count: number;
  updated_findings_count: number;
  resolved_findings_count: number;
  not_assessed_count: number;
  error_message: string | null;
  started_at: string;
  completed_at: string | null;
  is_simulated: boolean;
  environment_notice?: string;
}

export interface ScanFindingSummary {
  id: number;
  finding_code: string;
  source: "SEEDED" | "ENGINE";
  rule_id: string | null;
  event_type: string | null;
  title: string;
  resource_name: string;
  resource_type: ResourceType;
  category: string;
  severity: Severity;
  risk_score: number;
  status: FindingStatus;
  detected_at: string;
  last_detected_at: string | null;
  resolved_at: string | null;
}

export interface ScanRunDetail extends ScanRun {
  account_identifier: string;
  region: string;
  environment_type: string;
  duration_seconds: number | null;
  summary: Record<string, unknown>;
  findings: ScanFindingSummary[];
}

export interface AssessmentRunResponse extends ScanRun {
  summary: Record<string, unknown>;
}

export interface RuleCatalogueItem {
  rule_id: string;
  rule_name: string;
  resource_category: string;
  category: string;
  severity: Severity;
  risk_score: number;
  description: string;
  recommendation: string;
  enabled: boolean;
}

export interface AssessmentRulesResponse {
  environment_notice: string;
  total_rules: number;
  rules: RuleCatalogueItem[];
}

export interface AssessmentSummary {
  has_assessment: boolean;
  environment_notice: string;
  latest_scan_id: number | null;
  latest_scan_name: string | null;
  latest_status: string | null;
  last_assessed_at: string | null;
  resources_evaluated: number;
  rules_evaluated: number;
  rules_registered: number;
  total_detected_in_latest_scan: number;
  new_findings_count: number;
  updated_findings_count: number;
  resolved_findings_count: number;
  not_assessed_count: number;
  engine_open_findings: number;
  engine_resolved_findings: number;
  seeded_findings_total: number;
  severity_distribution: Record<Severity, number>;
  priority_distribution?: Record<PriorityLevel, number>;
  engine_posture_score: number | null;
  error_message: string | null;
}

export interface RemediationComplianceRef {
  framework_code: string;
  framework_name: string;
  control_id: string;
  title: string;
}

export interface RemediationGuidance {
  rule_id: string | null;
  guidance_title: string;
  why_it_matters: string;
  security_impact: string;
  steps: string[];
  current_configuration: Record<string, unknown>;
  recommended_configuration: Record<string, unknown>;
  operational_impact: string;
  expected_outcome: string;
  related_compliance_controls: RemediationComplianceRef[];
  priority: PriorityLevel;
  priority_label: string;
  risk_score: number;
  is_already_compliant?: boolean;
  can_edit_simulated_config: boolean;
  config_edit_mode: "S3_EDITOR_SUPPORTED" | "GUIDANCE_ONLY" | string;
  simulation_notice: string;
}

export interface RemediationAction {
  id: number;
  finding_id: number;
  finding_code: string;
  finding_title: string;
  finding_severity: Severity;
  finding_source?: "SEEDED" | "ENGINE";
  rule_id?: string | null;
  finding_priority?: PriorityLevel;
  finding_risk_score?: number;
  finding_status?: FindingStatus;
  resource_name: string;
  resource_type: ResourceType;
  proposed_action: string;
  action_details: Record<string, unknown>;
  approval_status: "PENDING" | "APPROVED" | "REJECTED";
  approved_by_name: string | null;
  approved_at: string | null;
  execution_status: "NOT_EXECUTED" | "SUCCESS" | "FAILED";
  executed_at: string | null;
  execution_result: string | null;
  created_at: string;
  is_preview_only: boolean;
  guidance?: RemediationGuidance | null;
}

export interface AuditLog {
  id: number;
  user_id: number | null;
  user_name: string;
  user_email: string | null;
  action: string;
  entity_type: string;
  entity_id: string;
  description: string;
  metadata: Record<string, unknown>;
  status: string;
  created_at: string;
}

export interface ApplicationSetting {
  id: number;
  setting_key: string;
  setting_value: string;
  updated_at: string;
}

export interface UserPreferences {
  display_simulation_badges: boolean;
  compact_table_density: boolean;
}

export interface SettingsOverview {
  environment_mode: string;
  cloud_connection_status: string;
  database_engine: string;
  database_status: string;
  phase: string;
  cloud_accounts: Array<{
    id: number;
    account_name: string;
    provider: string;
    account_identifier: string;
    environment_type: string;
    connection_status: string;
    region: string;
  }>;
  settings: ApplicationSetting[];
  preferences: UserPreferences;
}

export interface ReportsOverview {
  generated_at: string;
  generated_by: string;
  environment_mode: string;
  cloud_connection_status: string;
  is_simulated: boolean;
  security_score: number;
  total_resources: number;
  secure_resources: number;
  misconfigured_resources: number;
  total_scans: number;
  latest_scan_name: string | null;
  latest_scan_at: string | null;
  resource_breakdown: Array<{
    resource_type: ResourceType;
    total: number;
    secure: number;
    misconfigured: number;
  }>;
  finding_summary: {
    total: number;
    open: number;
    in_progress: number;
    resolved: number;
    accepted_risk: number;
    critical: number;
    high: number;
    medium: number;
    low: number;
  };
  remediation_summary: {
    total: number;
    pending: number;
    approved_awaiting: number;
    completed_simulated: number;
    rejected: number;
  };
  resources: Array<{
    id: number;
    resource_name: string;
    resource_type: ResourceType;
    resource_identifier: string;
    region: string;
    environment: string;
    security_status: string;
    updated_at: string;
  }>;
  findings: Array<{
    finding_code: string;
    title: string;
    resource_name: string;
    resource_type: ResourceType;
    category: string;
    severity: Severity;
    risk_score: number;
    status: FindingStatus;
    recommendation: string;
    detected_at: string;
  }>;
  remediations: Array<{
    id: number;
    finding_code: string;
    finding_severity: Severity;
    resource_name: string;
    proposed_action: string;
    approval_status: "PENDING" | "APPROVED" | "REJECTED";
    execution_status: "NOT_EXECUTED" | "SUCCESS" | "FAILED";
    approved_by_name: string | null;
    execution_result: string | null;
    created_at: string;
  }>;
  compliance_summary?: {
    compliance_notice: string;
    scan_name: string | null;
    assessed_at: string | null;
    has_persisted_results: boolean;
    seeded_findings_excluded: number;
    overall_compliance_percentage: number;
    overall_coverage_percentage: number;
    total_controls: number;
    assessed_controls: number;
    compliant_controls: number;
    non_compliant_controls: number;
    not_assessed_controls: number;
    frameworks: Array<{
      framework_code: string;
      framework_name: string;
      short_name: string;
      version: string;
      coverage_note: string;
      total_controls: number;
      assessed_controls: number;
      compliant_controls: number;
      non_compliant_controls: number;
      not_assessed_controls: number;
      compliance_percentage: number;
      coverage_percentage: number;
      passed_checks: number;
      failed_checks: number;
      not_assessed_checks: number;
    }>;
    controls: Array<{
      framework_code: string;
      framework_name: string;
      control_id: string;
      domain: string;
      title: string;
      severity: Severity;
      status: ComplianceStatus;
      mapped_rules: string[];
      assessed_checks: number;
      passed_checks: number;
      failed_checks: number;
      not_assessed_checks: number;
      check_pass_rate: number;
    }>;
  } | null;
}

export type ComplianceStatus = "COMPLIANT" | "NON_COMPLIANT" | "NOT_ASSESSED";
export type RuleCheckStatus = "PASS" | "FAIL" | "NOT_ASSESSED";

export interface ComplianceScanOption {
  id: number;
  scan_name: string;
  started_at: string;
  completed_at: string | null;
  has_persisted_results: boolean;
  persisted_checks_count: number;
}

export interface ComplianceFrameworkSummary {
  framework_code: string;
  framework_name: string;
  short_name: string;
  version: string;
  description: string;
  coverage_note: string;
  is_partial_coverage: boolean;
  is_simulated: boolean;
  total_controls: number;
  assessed_controls: number;
  compliant_controls: number;
  non_compliant_controls: number;
  not_assessed_controls: number;
  compliance_percentage: number;
  coverage_percentage: number;
  passed_checks: number;
  failed_checks: number;
  not_assessed_checks: number;
}

export interface ComplianceOverview {
  compliance_notice: string;
  environment_notice: string;
  is_partial_coverage: boolean;
  is_simulated: boolean;
  seeded_findings_excluded: number;
  scan_id: number | null;
  scan_name: string | null;
  assessed_at: string | null;
  has_persisted_results: boolean;
  data_mode: string;
  overall_compliance_percentage: number;
  overall_coverage_percentage: number;
  total_controls: number;
  assessed_controls: number;
  compliant_controls: number;
  non_compliant_controls: number;
  not_assessed_controls: number;
  total_rule_checks: number;
  frameworks: ComplianceFrameworkSummary[];
  available_scans: ComplianceScanOption[];
}

export interface ComplianceResourceCheck {
  resource_id: number;
  resource_name: string;
  resource_type: ResourceType;
  region: string;
  environment: string;
  rule_id: string;
  category: string;
  severity: Severity;
  status: RuleCheckStatus;
  title: string;
  description: string;
  evidence: Record<string, unknown>;
  assessed_at: string | null;
  finding_code?: string | null;
  finding_status?: string | null;
  finding_priority?: PriorityLevel | null;
}

export interface ComplianceControl {
  control_id: string;
  framework_code: string;
  domain: string;
  title: string;
  description: string;
  severity: Severity;
  mapped_rules: Array<{ rule_id: string; rule_name: string }>;
  resource_types: ResourceType[];
  status: ComplianceStatus;
  total_checks: number;
  assessed_checks: number;
  passed_checks: number;
  failed_checks: number;
  not_assessed_checks: number;
  check_pass_rate: number;
  resource_checks: ComplianceResourceCheck[];
}

export interface ComplianceFrameworkDetail {
  compliance_notice: string;
  environment_notice: string;
  scan_id: number | null;
  scan_name: string | null;
  assessed_at: string | null;
  has_persisted_results: boolean;
  data_mode: string;
  framework: ComplianceFrameworkSummary;
  total_controls_matched: number;
  controls: ComplianceControl[];
}

export interface MonitoringScanSummary {
  id: number;
  scan_name: string;
  scan_type: string;
  scan_source: string;
  scan_status: string;
  started_at: string;
  completed_at: string | null;
  total_resources: number;
  total_findings: number;
}

export interface MonitoringAlertSummary {
  total: number;
  critical: number;
  high: number;
  warning: number;
  info: number;
}

export interface MonitoringTrendPoint {
  scan_id: number;
  scan_name: string;
  scan_source: string;
  scan_status: string;
  timestamp: string;
  date: string;
  security_posture: number;
  risk_index: number;
  compliance_percentage: number | null;
  total_resources: number;
  total_findings: number;
  critical_findings: number;
}

export interface MonitoringSystemTelemetry {
  api_status: string;
  database_connected: boolean;
  database_engine: string;
  alembic_revision: string;
  rules_registered: number;
  environment_mode: string;
  cloud_connection_status: string;
  table_counts: Record<string, number>;
}

export interface MonitoringOverview {
  environment_notice: string;
  environment_mode: string;
  cloud_connection_status: string;
  is_simulated: boolean;
  scoring_source: string;
  security_posture: number;
  risk_index: number;
  average_resource_risk: number;
  open_findings_count: number;
  open_critical_findings: number;
  open_high_findings: number;
  open_medium_findings: number;
  open_low_findings: number;
  priority_distribution: Record<string, number>;
  pending_remediations_count: number;
  compliance_percentage: number;
  compliance_assessed_controls: number;
  compliance_total_controls: number;
  latest_scan: MonitoringScanSummary | null;
  alert_summary: MonitoringAlertSummary;
  historical_trends: MonitoringTrendPoint[];
  system_telemetry: MonitoringSystemTelemetry;
}

export interface MonitoringEvent {
  event_id: string;
  event_source: string;
  event_type: string;
  severity: string;
  category: string;
  title: string;
  description: string;
  actor: string;
  resource_id: number | null;
  resource_name: string | null;
  entity_type: string;
  entity_id: string;
  details: Record<string, unknown>;
  timestamp: string;
  is_simulated: boolean;
}

export interface MonitoringEventsResponse {
  environment_notice: string;
  include_redetected: boolean;
  items: MonitoringEvent[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface MonitoringAlert {
  alert_id: string;
  severity: string;
  category: string;
  source: string;
  title: string;
  description: string;
  resource_id: number | null;
  resource_name: string | null;
  entity_code: string;
  route: string;
  timestamp: string;
  is_simulated: boolean;
}

export interface MonitoringAlertsResponse {
  environment_notice: string;
  summary: MonitoringAlertSummary;
  total: number;
  alerts: MonitoringAlert[];
}

export interface ResourceTimelineEvent {
  event_id: string;
  event_type: string;
  category: string;
  severity: string;
  title: string;
  description: string;
  actor: string;
  details: Record<string, unknown>;
  timestamp: string;
}

export interface ResourceTimelineResponse {
  environment_notice: string;
  resource_id: number;
  resource_name: string;
  resource_type: string;
  security_status: string;
  risk_score: number;
  total_events: number;
  events: ResourceTimelineEvent[];
}
