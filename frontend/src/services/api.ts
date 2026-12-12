import type {
  AuditLog,
  CloudResource,
  CloudResourceDetail,
  DashboardAnalytics,
  DashboardSummary,
  DemoUser,
  HealthStatus,
  PaginatedResponse,
  RemediationAction,
  ScanRun,
  SecurityFinding,
  SecurityFindingDetail,
  SettingsOverview,
} from "@/types/api";

const API_BASE = "/api";

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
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
    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

function buildQuery(params: Record<string, string | number | undefined>): string {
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
    requestJson<DemoUser>("/auth/demo-login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  getDashboardSummary: () => requestJson<DashboardSummary>("/dashboard/summary"),
  getDashboardAnalytics: () => requestJson<DashboardAnalytics>("/dashboard/analytics"),

  getResources: (params: {
    search?: string;
    resource_type?: string;
    security_status?: string;
    region?: string;
    environment?: string;
    page?: number;
    page_size?: number;
  } = {}) => requestJson<PaginatedResponse<CloudResource>>(`/resources${buildQuery(params)}`),

  getResourceDetail: (resourceId: number) =>
    requestJson<CloudResourceDetail>(`/resources/${resourceId}`),

  getFindings: (params: {
    search?: string;
    severity?: string;
    category?: string;
    status?: string;
    resource_type?: string;
    page?: number;
    page_size?: number;
  } = {}) => requestJson<PaginatedResponse<SecurityFinding>>(`/findings${buildQuery(params)}`),

  getFindingDetail: (findingId: number) =>
    requestJson<SecurityFindingDetail>(`/findings/${findingId}`),

  getScans: (params: {
    search?: string;
    scan_status?: string;
    scan_type?: string;
    page?: number;
    page_size?: number;
  } = {}) => requestJson<PaginatedResponse<ScanRun>>(`/scans${buildQuery(params)}`),

  getRemediations: (params: {
    search?: string;
    approval_status?: string;
    execution_status?: string;
    page?: number;
    page_size?: number;
  } = {}) => requestJson<PaginatedResponse<RemediationAction>>(`/remediations${buildQuery(params)}`),

  getAuditLogs: (params: {
    search?: string;
    action?: string;
    entity_type?: string;
    page?: number;
    page_size?: number;
  } = {}) => requestJson<PaginatedResponse<AuditLog>>(`/audit-logs${buildQuery(params)}`),

  getSettings: () => requestJson<SettingsOverview>("/settings"),
};
