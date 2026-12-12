export type Severity = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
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
  total_resources: number;
  secure_resources: number;
  misconfigured_resources: number;
  critical_findings: number;
  high_findings: number;
  medium_findings: number;
  low_findings: number;
  open_findings: number;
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
  title: string;
  resource_name: string;
  resource_type: ResourceType;
  category: string;
  severity: Severity;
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
  created_at: string;
  updated_at: string;
  is_simulated: boolean;
}

export interface CloudResourceDetail extends CloudResource {
  configuration: Record<string, unknown>;
  findings: Array<{
    id: number;
    finding_code: string;
    title: string;
    severity: Severity;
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
  title: string;
  category: string;
  severity: Severity;
  risk_score: number;
  status: FindingStatus;
  recommendation: string;
  detected_at: string;
  resolved_at: string | null;
  is_simulated: boolean;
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
}

export interface ScanRun {
  id: number;
  cloud_account_id: number;
  account_name: string;
  scan_name: string;
  scan_type: string;
  scan_status: string;
  total_resources: number;
  total_findings: number;
  critical_findings: number;
  high_findings: number;
  medium_findings: number;
  low_findings: number;
  started_at: string;
  completed_at: string | null;
  is_simulated: boolean;
}

export interface RemediationAction {
  id: number;
  finding_id: number;
  finding_code: string;
  finding_title: string;
  finding_severity: Severity;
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
}
