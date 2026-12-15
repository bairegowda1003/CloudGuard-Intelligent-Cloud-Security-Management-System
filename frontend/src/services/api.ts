import type {
  AssessmentRulesResponse,
  AssessmentRunResponse,
  AssessmentSummary,
  AuditLog,
  AuthLoginResponse,
  CloudResource,
  CloudResourceDetail,
  ComplianceFrameworkDetail,
  ComplianceOverview,
  DashboardAnalytics,
  DashboardSummary,
  DemoUser,
  HealthStatus,
  LogoutResponse,
  MonitoringAlertsResponse,
  MonitoringEventsResponse,
  MonitoringOverview,
  PaginatedResponse,
  RemediationAction,
  ReportsOverview,
  ResourceTimelineResponse,
  S3BucketEditableConfig,
  ScanFindingSummary,
  ScanRun,
  ScanRunDetail,
  SecurityFinding,
  SecurityFindingDetail,
  SettingsOverview,
  UserPreferences,
} from "@/types/api";

const API_BASE = "/api";
const AUTH_TOKEN_KEY = "cloudguard_auth_token";
const LEGACY_USER_KEY = "cloudguard_phase1_demo_user";

let unauthorizedHandler: (() => void) | null = null;

export function getStoredAuthToken(): string | null {
  try {
    return localStorage.getItem(AUTH_TOKEN_KEY) ?? sessionStorage.getItem(AUTH_TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setStoredAuthToken(token: string, remember: boolean): void {
  try {
    localStorage.removeItem(LEGACY_USER_KEY);
    sessionStorage.removeItem(LEGACY_USER_KEY);
    if (remember) {
      localStorage.setItem(AUTH_TOKEN_KEY, token);
      sessionStorage.removeItem(AUTH_TOKEN_KEY);
    } else {
      sessionStorage.setItem(AUTH_TOKEN_KEY, token);
      localStorage.removeItem(AUTH_TOKEN_KEY);
    }
  } catch {
    // Ignore storage quota / privacy mode restrictions
  }
}

export function clearStoredAuthToken(): void {
  try {
    localStorage.removeItem(AUTH_TOKEN_KEY);
    sessionStorage.removeItem(AUTH_TOKEN_KEY);
    localStorage.removeItem(LEGACY_USER_KEY);
    sessionStorage.removeItem(LEGACY_USER_KEY);
  } catch {
    // Ignore storage errors
  }
}

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getStoredAuthToken();
  const headers = new Headers({
    "Content-Type": "application/json",
  });
  if (init?.headers) {
    new Headers(init.headers).forEach((value, key) => {
      headers.set(key, value);
    });
  }
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const errBody = await response.json();
      if (typeof errBody?.detail === "string") {
        message = errBody.detail;
      }
    } catch {
      // Ignore JSON parse error on non-JSON error bodies
    }

    if (response.status === 401 && path !== "/auth/demo-login") {
      clearStoredAuthToken();
      unauthorizedHandler?.();
    }

    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

function buildQuery(params: Record<string, string | number | boolean | undefined>): string {
  const sp = new URLSearchParams();
  for (const [key, val] of Object.entries(params)) {
    if (val !== undefined && val !== "" && val !== "ALL") {
      sp.set(key, String(val));
    }
  }
  const qs = sp.toString();
  return qs ? `?${qs}` : "";
}

export const api = {
  getHealth: () => requestJson<HealthStatus>("/health"),

  demoLogin: (email: string, password: string) =>
    requestJson<AuthLoginResponse>("/auth/demo-login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  getCurrentUser: () => requestJson<DemoUser>("/auth/me"),

  logout: () =>
    requestJson<LogoutResponse>("/auth/logout", {
      method: "POST",
    }),

  getDashboardSummary: () => requestJson<DashboardSummary>("/dashboard/summary"),
  getDashboardAnalytics: () => requestJson<DashboardAnalytics>("/dashboard/analytics"),

  getResources: (params: {
    search?: string;
    resource_type?: string;
    security_status?: string;
    region?: string;
    environment?: string;
    sort_by?: string;
    page?: number;
    page_size?: number;
  } = {}) => requestJson<PaginatedResponse<CloudResource>>(`/resources${buildQuery(params)}`),

  getResourceDetail: (resourceId: number) =>
    requestJson<CloudResourceDetail>(`/resources/${resourceId}`),

  getResourceTimeline: (
    resourceId: number,
    params: { include_redetected?: boolean } = {}
  ) =>
    requestJson<ResourceTimelineResponse>(
      `/resources/${resourceId}/timeline${buildQuery(params)}`
    ),

  updateResourceConfiguration: (
    resourceId: number,
    configuration: S3BucketEditableConfig
  ) =>
    requestJson<CloudResourceDetail>(`/resources/${resourceId}/configuration`, {
      method: "POST",
      body: JSON.stringify({ configuration }),
    }),

  getFindings: (params: {
    search?: string;
    severity?: string;
    priority?: string;
    category?: string;
    status?: string;
    resource_type?: string;
    source?: string;
    rule_id?: string;
    sort_by?: string;
    page?: number;
    page_size?: number;
  } = {}) => requestJson<PaginatedResponse<SecurityFinding>>(`/findings${buildQuery(params)}`),

  getFindingDetail: (findingId: number) =>
    requestJson<SecurityFindingDetail>(`/findings/${findingId}`),

  getScans: (params: {
    search?: string;
    scan_status?: string;
    scan_type?: string;
    scan_source?: string;
    page?: number;
    page_size?: number;
  } = {}) => requestJson<PaginatedResponse<ScanRun>>(`/scans${buildQuery(params)}`),

  getScanDetail: (scanId: number) =>
    requestJson<ScanRunDetail>(`/scans/${scanId}`),

  getScanFindings: (scanId: number) =>
    requestJson<ScanFindingSummary[]>(`/scans/${scanId}/findings`),

  runAssessment: (params: { resource_type?: string; cloud_account_id?: number } = {}) =>
    requestJson<AssessmentRunResponse>("/scans/assessment", {
      method: "POST",
      body: JSON.stringify(params),
    }),

  getAssessmentRules: () =>
    requestJson<AssessmentRulesResponse>("/assessment/rules"),

  getAssessmentSummary: () =>
    requestJson<AssessmentSummary>("/assessment/summary"),

  getRemediations: (params: {
    search?: string;
    approval_status?: string;
    execution_status?: string;
    page?: number;
    page_size?: number;
  } = {}) => requestJson<PaginatedResponse<RemediationAction>>(`/remediations${buildQuery(params)}`),

  proposeRemediation: (findingId: number, note?: string) =>
    requestJson<RemediationAction>("/remediations/propose", {
      method: "POST",
      body: JSON.stringify({
        finding_id: findingId,
        note: note || undefined,
      }),
    }),

  decideRemediation: (
    remediationId: number,
    decision: "APPROVED" | "REJECTED",
    comment?: string
  ) =>
    requestJson<RemediationAction>(`/remediations/${remediationId}/decision`, {
      method: "POST",
      body: JSON.stringify({ decision, comment: comment || undefined }),
    }),

  applyRemediationSimulation: (
    remediationId: number,
    note?: string
  ) =>
    requestJson<RemediationAction>(`/remediations/${remediationId}/apply-simulation`, {
      method: "POST",
      body: JSON.stringify({
        confirm_simulation: true,
        note: note || undefined,
      }),
    }),

  getReportsOverview: () => requestJson<ReportsOverview>("/reports/overview"),

  getMonitoringOverview: () =>
    requestJson<MonitoringOverview>("/monitoring/overview"),

  getMonitoringEvents: (params: {
    search?: string;
    severity?: string;
    category?: string;
    source?: string;
    include_redetected?: boolean;
    page?: number;
    page_size?: number;
  } = {}) =>
    requestJson<MonitoringEventsResponse>(`/monitoring/events${buildQuery(params)}`),

  getMonitoringAlerts: (params: {
    severity?: string;
    category?: string;
  } = {}) =>
    requestJson<MonitoringAlertsResponse>(`/monitoring/alerts${buildQuery(params)}`),

  getComplianceOverview: (params: { scan_id?: number } = {}) =>
    requestJson<ComplianceOverview>(`/compliance/overview${buildQuery(params)}`),

  getComplianceFrameworkDetail: (
    frameworkCode: string,
    params: {
      scan_id?: number;
      status?: string;
      resource_type?: string;
      search?: string;
    } = {}
  ) =>
    requestJson<ComplianceFrameworkDetail>(
      `/compliance/frameworks/${encodeURIComponent(frameworkCode)}${buildQuery(params)}`
    ),

  getAuditLogs: (params: {
    search?: string;
    action?: string;
    entity_type?: string;
    status?: string;
    page?: number;
    page_size?: number;
  } = {}) => requestJson<PaginatedResponse<AuditLog>>(`/audit-logs${buildQuery(params)}`),

  getSettings: () => requestJson<SettingsOverview>("/settings"),

  updateSettingsPreferences: (prefs: UserPreferences) =>
    requestJson<UserPreferences>("/settings/preferences", {
      method: "POST",
      body: JSON.stringify(prefs),
    }),
};
