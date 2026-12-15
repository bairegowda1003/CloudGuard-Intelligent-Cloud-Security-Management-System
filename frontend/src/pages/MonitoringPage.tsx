import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertOctagon,
  ArrowRight,
  BellRing,
  Cpu,
  Database,
  Eye,
  Gauge,
  RefreshCw,
  Search,
  ServerCog,
  ShieldAlert,
} from "lucide-react";
import { Link } from "react-router-dom";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge, SeverityBadge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input, Select } from "@/components/ui/input";
import { TablePagination } from "@/components/ui/pagination";
import {
  EmptyState,
  ErrorState,
  LoadingState,
  SimulatedDataNotice,
  TableLoadingState,
} from "@/components/ui/states";
import { useTheme } from "@/context/ThemeContext";
import { formatDateTime } from "@/lib/utils";
import { api } from "@/services/api";
import type {
  MonitoringAlert,
  MonitoringEvent,
  MonitoringOverview,
} from "@/types/api";

function alertBadgeVariant(
  severity: string
): "critical" | "high" | "warning" | "info" {
  const s = severity.toUpperCase();
  if (s === "CRITICAL") return "critical";
  if (s === "HIGH") return "high";
  if (s === "WARNING" || s === "MEDIUM") return "warning";
  return "info";
}

export function MonitoringPage() {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === "dark";

  const [overview, setOverview] = useState<MonitoringOverview | null>(null);
  const [alerts, setAlerts] = useState<MonitoringAlert[]>([]);
  const [alertsTotal, setAlertsTotal] = useState(0);
  const [events, setEvents] = useState<MonitoringEvent[]>([]);
  const [eventsTotal, setEventsTotal] = useState(0);
  const [eventsTotalPages, setEventsTotalPages] = useState(1);

  const [loadingOverview, setLoadingOverview] = useState(true);
  const [loadingAlerts, setLoadingAlerts] = useState(true);
  const [loadingEvents, setLoadingEvents] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Alert filters
  const [alertSeverity, setAlertSeverity] = useState("ALL");
  const [alertCategory, setAlertCategory] = useState("ALL");

  // Event filters & pagination
  const [eventSearch, setEventSearch] = useState("");
  const [eventSeverity, setEventSeverity] = useState("ALL");
  const [eventCategory, setEventCategory] = useState("ALL");
  const [eventSource, setEventSource] = useState("ALL");
  const [includeRedetected, setIncludeRedetected] = useState(false);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);

  const [inspectedEvent, setInspectedEvent] = useState<MonitoringEvent | null>(
    null
  );

  const loadOverview = useCallback(async () => {
    setLoadingOverview(true);
    setError(null);
    try {
      const data = await api.getMonitoringOverview();
      setOverview(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to load security monitoring overview."
      );
    } finally {
      setLoadingOverview(false);
    }
  }, []);

  const loadAlerts = useCallback(async () => {
    setLoadingAlerts(true);
    try {
      const res = await api.getMonitoringAlerts({
        severity: alertSeverity,
        category: alertCategory,
      });
      setAlerts(res.alerts);
      setAlertsTotal(res.total);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to load active security alerts."
      );
    } finally {
      setLoadingAlerts(false);
    }
  }, [alertSeverity, alertCategory]);

  const loadEvents = useCallback(async () => {
    setLoadingEvents(true);
    try {
      const res = await api.getMonitoringEvents({
        search: eventSearch || undefined,
        severity: eventSeverity,
        category: eventCategory,
        source: eventSource,
        include_redetected: includeRedetected,
        page,
        page_size: pageSize,
      });
      setEvents(res.items);
      setEventsTotal(res.total);
      setEventsTotalPages(res.total_pages);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to load security event timeline."
      );
    } finally {
      setLoadingEvents(false);
    }
  }, [
    eventSearch,
    eventSeverity,
    eventCategory,
    eventSource,
    includeRedetected,
    page,
    pageSize,
  ]);

  useEffect(() => {
    void loadOverview();
  }, [loadOverview]);

  useEffect(() => {
    void loadAlerts();
  }, [loadAlerts]);

  useEffect(() => {
    void loadEvents();
  }, [loadEvents]);

  const handleRefreshAll = () => {
    void Promise.all([loadOverview(), loadAlerts(), loadEvents()]);
  };

  if (loadingOverview && !overview) {
    return (
      <LoadingState message="Loading CloudGuard security observability telemetry..." />
    );
  }

  if (error && !overview) {
    return <ErrorState message={error} onRetry={handleRefreshAll} />;
  }

  const gridStroke = isDark ? "#293B53" : "#E1E7EF";
  const tickFill = isDark ? "#A5B4C7" : "#64748B";
  const primaryColor = isDark ? "#6685FF" : "#315CF5";
  const successColor = isDark ? "#25B88A" : "#159B79";
  const criticalColor = isDark ? "#F16B7A" : "#DC455B";
  const accentColor = isDark ? "#35C6D5" : "#20B8C9";
  const tooltipStyle = {
    backgroundColor: isDark ? "#1B2B42" : "#FFFFFF",
    border: `1px solid ${gridStroke}`,
    borderRadius: "10px",
    fontSize: "12px",
    color: isDark ? "#F1F5F9" : "#152B46",
  };

  return (
    <div className="space-y-5">
      {/* Header Banner */}
      <div className="cg-card flex flex-col gap-3 rounded-xl p-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="font-display text-base font-bold text-[var(--cg-text)]">
              Security Observability &amp; Monitoring
            </h2>
            <SimulatedDataNotice label="LOCAL_SIMULATION · Simulated Telemetry" />
          </div>
          <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
            Unified view of active P1/Critical alerts, security posture and
            compliance history, audit/assessment event streams, and system telemetry.
          </p>
        </div>

        <Button variant="secondary" size="sm" onClick={handleRefreshAll}>
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh Telemetry
        </Button>
      </div>

      {/* Overview KPI Strip */}
      {overview && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-[var(--cg-text-muted)]">
                  Security Posture (0–100%)
                </span>
                <Gauge className="h-4 w-4 text-[var(--cg-success)]" />
              </div>
              <div className="mt-2 font-display text-2xl font-bold text-[var(--cg-text)]">
                {overview.security_posture.toFixed(1)}%
              </div>
              <div className="mt-1 text-[11px] text-[var(--cg-text-muted)]">
                Source: {overview.scoring_source} · Compliance:{" "}
                {overview.compliance_percentage.toFixed(1)}%
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-[var(--cg-text-muted)]">
                  Scan Risk Index (0–100)
                </span>
                <Activity className="h-4 w-4 text-[var(--cg-primary)]" />
              </div>
              <div className="mt-2 font-display text-2xl font-bold text-[var(--cg-text)]">
                {overview.risk_index.toFixed(1)}
              </div>
              <div className="mt-1 text-[11px] text-[var(--cg-text-muted)]">
                Avg resource risk: {overview.average_resource_risk.toFixed(1)} / 100
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-[var(--cg-text-muted)]">
                  Active Alerts
                </span>
                <BellRing className="h-4 w-4 text-[var(--cg-critical)]" />
              </div>
              <div className="mt-2 font-display text-2xl font-bold text-[var(--cg-text)]">
                {overview.alert_summary.total}
              </div>
              <div className="mt-1 text-[11px] text-[var(--cg-text-muted)]">
                {overview.alert_summary.critical} Critical ·{" "}
                {overview.alert_summary.high} High ·{" "}
                {overview.alert_summary.warning} Warning
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-[var(--cg-text-muted)]">
                  Critical &amp; High Open Risks
                </span>
                <AlertOctagon className="h-4 w-4 text-[var(--cg-warning)]" />
              </div>
              <div className="mt-2 font-display text-2xl font-bold text-[var(--cg-text)]">
                {overview.open_critical_findings + overview.open_high_findings}
              </div>
              <div className="mt-1 text-[11px] text-[var(--cg-text-muted)]">
                {overview.open_critical_findings} Critical ·{" "}
                {overview.open_high_findings} High ({overview.open_findings_count}{" "}
                open)
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-[var(--cg-text-muted)]">
                  Latest Assessment &amp; Queue
                </span>
                <Cpu className="h-4 w-4 text-[var(--cg-accent)]" />
              </div>
              <div className="mt-2 truncate font-display text-lg font-bold text-[var(--cg-text)]">
                {overview.latest_scan?.scan_name ?? "No Scans Yet"}
              </div>
              <div className="mt-1 text-[11px] text-[var(--cg-text-muted)]">
                {overview.latest_scan?.scan_status ?? "IDLE"} ·{" "}
                {overview.pending_remediations_count} pending remediations
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Historical Posture/Compliance Trends & System Telemetry */}
      {overview && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <Card className="lg:col-span-8">
            <CardHeader>
              <CardTitle>Historical Posture, Risk &amp; Compliance Trend</CardTitle>
              <CardDescription>
                Security Posture (0–100%), Scan Risk Index (0–100), and P6
                Compliance (%) across historical snapshots
              </CardDescription>
            </CardHeader>
            <CardContent>
              {overview.historical_trends.length === 0 ? (
                <EmptyState
                  title="No historical scan trends available"
                  description="Run a simulated security assessment in Scan History or Dashboard to generate longitudinal posture metrics."
                />
              ) : (
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                      data={overview.historical_trends}
                      margin={{ top: 10, right: 12, left: -14, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                      <XAxis
                        dataKey="scan_name"
                        tick={{ fill: tickFill, fontSize: 10 }}
                        axisLine={{ stroke: gridStroke }}
                      />
                      <YAxis
                        domain={[0, 100]}
                        tick={{ fill: tickFill, fontSize: 11 }}
                        axisLine={{ stroke: gridStroke }}
                      />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Legend
                        verticalAlign="top"
                        height={28}
                        formatter={(value) => (
                          <span className="text-[11px] font-medium text-[var(--cg-text-muted)]">
                            {value}
                          </span>
                        )}
                      />
                      <Line
                        type="monotone"
                        dataKey="security_posture"
                        name="Security Posture (%)"
                        stroke={successColor}
                        strokeWidth={2.5}
                        dot={{ r: 3.5 }}
                      />
                      <Line
                        type="monotone"
                        dataKey="risk_index"
                        name="Scan Risk Index (0–100)"
                        stroke={criticalColor}
                        strokeWidth={2}
                        dot={{ r: 3 }}
                      />
                      <Line
                        type="monotone"
                        dataKey="compliance_percentage"
                        name="Compliance (%)"
                        stroke={primaryColor}
                        strokeWidth={2}
                        strokeDasharray="4 4"
                        connectNulls
                        dot={{ r: 3.5, fill: accentColor }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </CardContent>
          </Card>

          <Card className="lg:col-span-4">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <ServerCog className="h-4 w-4 text-[var(--cg-primary)]" />
                System Telemetry
              </CardTitle>
              <CardDescription>
                Authenticated local service and SQLite status
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              <div className="space-y-2 rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3">
                <div className="flex items-center justify-between">
                  <span className="text-[var(--cg-text-muted)]">API Status</span>
                  <StatusBadge status={overview.system_telemetry.api_status} />
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-[var(--cg-text-muted)]">Database</span>
                  <span className="flex items-center gap-1 font-medium text-[var(--cg-text)]">
                    <Database className="h-3.5 w-3.5 text-[var(--cg-success)]" />
                    {overview.system_telemetry.database_connected
                      ? "Connected"
                      : "Degraded"}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-[var(--cg-text-muted)]">Migration Rev</span>
                  <span className="font-mono text-[11px] font-semibold text-[var(--cg-primary)]">
                    {overview.system_telemetry.alembic_revision}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-[var(--cg-text-muted)]">Rules Registered</span>
                  <span className="font-mono font-bold">
                    {overview.system_telemetry.rules_registered}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-[var(--cg-text-muted)]">Cloud Mode</span>
                  <Badge variant="muted">
                    {overview.system_telemetry.environment_mode}
                  </Badge>
                </div>
              </div>

              <div>
                <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  SQLite Record Telemetry
                </div>
                <div className="grid grid-cols-2 gap-1.5 text-[11px]">
                  {Object.entries(overview.system_telemetry.table_counts).map(
                    ([tbl, cnt]) => (
                      <div
                        key={tbl}
                        className="flex items-center justify-between rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] px-2.5 py-1.5"
                      >
                        <span className="truncate text-[var(--cg-text-muted)]">
                          {tbl.replace(/_/g, " ")}
                        </span>
                        <span className="font-mono font-bold text-[var(--cg-text)]">
                          {cnt}
                        </span>
                      </div>
                    )
                  )}
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Active Security Alerts */}
      <Card>
        <CardHeader className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle className="flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-[var(--cg-critical)]" />
                Active Security Alerts ({alertsTotal})
              </CardTitle>
              <CardDescription className="mt-0.5 text-xs">
                Open P1/Critical engine findings, failed scans, pending
                remediation actions, and simulated configuration changes
              </CardDescription>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Select
                value={alertSeverity}
                onChange={(e) => setAlertSeverity(e.target.value)}
                aria-label="Filter alerts by severity"
                className="w-36 text-xs"
              >
                <option value="ALL">All Severities</option>
                <option value="CRITICAL">Critical</option>
                <option value="HIGH">High</option>
                <option value="WARNING">Warning</option>
                <option value="INFO">Info</option>
              </Select>

              <Select
                value={alertCategory}
                onChange={(e) => setAlertCategory(e.target.value)}
                aria-label="Filter alerts by category"
                className="w-48 text-xs"
              >
                <option value="ALL">All Categories</option>
                <option value="CRITICAL_FINDING">Critical Findings</option>
                <option value="AUTH">Authentication &amp; Access</option>
                <option value="ASSESSMENT_FAILURE">Assessment Failures</option>
                <option value="REMEDIATION_PENDING">Pending Remediations</option>
                <option value="CONFIG_CHANGE">Config Changes</option>
              </Select>
            </div>
          </div>
        </CardHeader>

        <CardContent>
          {loadingAlerts ? (
            <TableLoadingState rows={3} />
          ) : alerts.length === 0 ? (
            <EmptyState
              title="No active alerts matching filters"
              description="Adjust alert severity/category filters or inspect resolved history below."
              actionLabel="Reset Alert Filters"
              onAction={() => {
                setAlertSeverity("ALL");
                setAlertCategory("ALL");
              }}
            />
          ) : (
            <div className="grid grid-cols-1 gap-2.5 md:grid-cols-2">
              {alerts.map((alert) => (
                <div
                  key={alert.alert_id}
                  className="flex flex-col justify-between gap-2 rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3.5 text-xs"
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge variant={alertBadgeVariant(alert.severity)}>
                          {alert.severity}
                        </Badge>
                        <Badge variant="muted">
                          {alert.category.replace(/_/g, " ")}
                        </Badge>
                        <span className="font-mono text-[11px] font-bold text-[var(--cg-primary)]">
                          {alert.entity_code}
                        </span>
                      </div>
                      <span className="text-[10px] text-[var(--cg-text-muted)]">
                        {formatDateTime(alert.timestamp)}
                      </span>
                    </div>
                    <div className="font-semibold text-[var(--cg-text)]">
                      {alert.title}
                    </div>
                    <p className="text-[11px] leading-relaxed text-[var(--cg-text-muted)]">
                      {alert.description}
                    </p>
                  </div>

                  <div className="flex items-center justify-between border-t border-[var(--cg-border)] pt-2">
                    <span className="text-[10px] text-[var(--cg-text-muted)]">
                      Source: {alert.source}
                      {alert.resource_name ? ` · ${alert.resource_name}` : ""}
                    </span>
                    <Link
                      to={alert.route}
                      className="inline-flex items-center gap-1 text-[11px] font-semibold text-[var(--cg-primary)] hover:underline"
                    >
                      Investigate
                      <ArrowRight className="h-3 w-3" />
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Unified Security Event Timeline */}
      <Card>
        <CardHeader className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle className="flex items-center gap-2">
                <Activity className="h-4 w-4 text-[var(--cg-primary)]" />
                Unified Security Event Timeline ({eventsTotal})
              </CardTitle>
              <CardDescription className="mt-0.5 text-xs">
                Consolidated feed combining Audit Logs, Scan Finding Events, and
                Scan Runs
              </CardDescription>
            </div>

            <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-[var(--cg-text-muted)]">
              <input
                type="checkbox"
                checked={includeRedetected}
                onChange={(e) => {
                  setIncludeRedetected(e.target.checked);
                  setPage(1);
                }}
                className="h-3.5 w-3.5 rounded border-[var(--cg-border)] accent-[var(--cg-primary)]"
              />
              Include repeated RE_DETECTED events
            </label>
          </div>

          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--cg-text-muted)]" />
              <Input
                value={eventSearch}
                onChange={(e) => {
                  setEventSearch(e.target.value);
                  setPage(1);
                }}
                placeholder="Search event, resource, entity..."
                className="pl-8 text-xs"
              />
            </div>

            <Select
              value={eventCategory}
              onChange={(e) => {
                setEventCategory(e.target.value);
                setPage(1);
              }}
              aria-label="Filter events by category"
              className="text-xs"
            >
              <option value="ALL">All Categories</option>
              <option value="FINDING_LIFECYCLE">Finding Lifecycle</option>
              <option value="ASSESSMENT">Assessment</option>
              <option value="CONFIG_CHANGE">Config Change</option>
              <option value="REMEDIATION">Remediation</option>
              <option value="SYSTEM">System</option>
              <option value="AUTH">Auth</option>
            </Select>

            <Select
              value={eventSeverity}
              onChange={(e) => {
                setEventSeverity(e.target.value);
                setPage(1);
              }}
              aria-label="Filter events by severity"
              className="text-xs"
            >
              <option value="ALL">All Severities</option>
              <option value="CRITICAL">Critical</option>
              <option value="HIGH">High</option>
              <option value="WARNING">Warning</option>
              <option value="MEDIUM">Medium</option>
              <option value="INFO">Info</option>
              <option value="LOW">Low</option>
            </Select>

            <Select
              value={eventSource}
              onChange={(e) => {
                setEventSource(e.target.value);
                setPage(1);
              }}
              aria-label="Filter events by source"
              className="text-xs"
            >
              <option value="ALL">All Sources</option>
              <option value="AUDIT_LOG">Audit Logs</option>
              <option value="SCAN_FINDING_EVENT">Scan Finding Events</option>
              <option value="SCAN_RUN">Scan Runs</option>
            </Select>
          </div>
        </CardHeader>

        <CardContent>
          {loadingEvents ? (
            <TableLoadingState rows={6} />
          ) : events.length === 0 ? (
            <EmptyState
              title="No matching security events"
              description="Reset filters or run a simulated assessment to inspect telemetry."
              actionLabel="Reset Event Filters"
              onAction={() => {
                setEventSearch("");
                setEventCategory("ALL");
                setEventSeverity("ALL");
                setEventSource("ALL");
                setIncludeRedetected(false);
                setPage(1);
              }}
            />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[var(--cg-border)] text-[11px] uppercase tracking-wider text-[var(--cg-text-muted)]">
                      <th className="pb-3 pr-3 font-semibold">Timestamp</th>
                      <th className="pb-3 pr-3 font-semibold">Severity</th>
                      <th className="pb-3 pr-3 font-semibold">Category</th>
                      <th className="pb-3 pr-3 font-semibold">Event &amp; Summary</th>
                      <th className="pb-3 pr-3 font-semibold">Source</th>
                      <th className="pb-3 pr-3 font-semibold">Actor</th>
                      <th className="pb-3 text-right font-semibold">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--cg-border)]">
                    {events.map((ev) => (
                      <tr
                        key={ev.event_id}
                        className="transition-colors hover:bg-[var(--cg-elevated)]"
                      >
                        <td className="whitespace-nowrap py-3 pr-3 text-[var(--cg-text-muted)]">
                          {formatDateTime(ev.timestamp)}
                        </td>
                        <td className="py-3 pr-3">
                          <SeverityBadge severity={ev.severity} />
                        </td>
                        <td className="py-3 pr-3">
                          <Badge variant="muted">
                            {ev.category.replace(/_/g, " ")}
                          </Badge>
                        </td>
                        <td className="max-w-md py-3 pr-3">
                          <div className="font-semibold text-[var(--cg-text)]">
                            {ev.title}
                          </div>
                          <div className="mt-0.5 text-[11px] text-[var(--cg-text-muted)]">
                            {ev.description}
                          </div>
                        </td>
                        <td className="py-3 pr-3 font-mono text-[10px] font-semibold text-[var(--cg-primary)]">
                          {ev.event_source}
                        </td>
                        <td className="py-3 pr-3 text-[var(--cg-text)]">
                          {ev.actor}
                        </td>
                        <td className="py-3 text-right">
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => setInspectedEvent(ev)}
                          >
                            <Eye className="h-3.5 w-3.5" />
                            Inspect
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <TablePagination
                page={page}
                pageSize={pageSize}
                total={eventsTotal}
                totalPages={eventsTotalPages}
                onPageChange={setPage}
                onPageSizeChange={(next) => {
                  setPageSize(next);
                  setPage(1);
                }}
              />
            </>
          )}
        </CardContent>
      </Card>

      {/* Event Details Modal */}
      <Dialog
        open={Boolean(inspectedEvent)}
        onOpenChange={(open) => {
          if (!open) setInspectedEvent(null);
        }}
      >
        <DialogContent className="max-h-[85vh] max-w-2xl overflow-y-auto">
          {inspectedEvent && (
            <div className="space-y-4">
              <DialogHeader>
                <div className="flex flex-wrap items-center gap-2 pr-6">
                  <SeverityBadge severity={inspectedEvent.severity} />
                  <Badge variant="muted">
                    {inspectedEvent.category.replace(/_/g, " ")}
                  </Badge>
                  <Badge variant="info">{inspectedEvent.event_source}</Badge>
                </div>
                <DialogTitle className="mt-1">{inspectedEvent.title}</DialogTitle>
                <DialogDescription>
                  {formatDateTime(inspectedEvent.timestamp)} · Actor:{" "}
                  {inspectedEvent.actor} · Entity: {inspectedEvent.entity_id}
                </DialogDescription>
              </DialogHeader>

              <p className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs text-[var(--cg-text)]">
                {inspectedEvent.description}
              </p>

              <div>
                <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Sanitized Telemetry Details (LOCAL_SIMULATION)
                </h4>
                <pre className="overflow-x-auto rounded-xl border border-[var(--cg-border)] bg-[#0B1220] p-3.5 font-mono text-[11px] text-[#E2E8F0]">
                  {JSON.stringify(inspectedEvent.details, null, 2)}
                </pre>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
