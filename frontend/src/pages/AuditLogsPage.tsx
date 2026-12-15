import { useCallback, useEffect, useState } from "react";
import { Eye, RotateCcw, ScrollText, Search, ShieldCheck } from "lucide-react";
import { Badge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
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
  SimulatedDataNotice,
  TableLoadingState,
} from "@/components/ui/states";
import { formatDateTime } from "@/lib/utils";
import { api } from "@/services/api";
import type { AuditLog } from "@/types/api";

const AUDIT_ENTITY_OPTIONS = [
  { value: "ALL", label: "All Entities" },
  { value: "AUTH_SESSION", label: "Auth Session" },
  { value: "CLOUD_RESOURCE", label: "Cloud Resource" },
  { value: "SCAN_RUN", label: "Scan Run" },
  { value: "SECURITY_FINDING", label: "Security Finding" },
  { value: "REMEDIATION_ACTION", label: "Remediation Action" },
  { value: "SYSTEM", label: "System" },
  { value: "CLOUD_ACCOUNT", label: "Cloud Account" },
  { value: "CLOUD_INTEGRATION", label: "Cloud Integration" },
];

const AUDIT_ACTION_OPTIONS = [
  { value: "ALL", label: "All Actions" },
  { value: "AUTH_LOGIN_SUCCESS", label: "AUTH_LOGIN_SUCCESS" },
  { value: "AUTH_LOGIN_FAILED", label: "AUTH_LOGIN_FAILED" },
  { value: "AUTH_LOGOUT", label: "AUTH_LOGOUT" },
  { value: "AUTH_TOKEN_INVALID", label: "AUTH_TOKEN_INVALID" },
  { value: "AUTH_TOKEN_EXPIRED", label: "AUTH_TOKEN_EXPIRED" },
  { value: "AUTH_UNAUTHORIZED_ACCESS", label: "AUTH_UNAUTHORIZED_ACCESS" },
  { value: "ASSESSMENT_SCAN_COMPLETED", label: "ASSESSMENT_SCAN_COMPLETED" },
  { value: "ASSESSMENT_SCAN_FAILED", label: "ASSESSMENT_SCAN_FAILED" },
  {
    value: "SIMULATED_RESOURCE_CONFIGURATION_UPDATED",
    label: "SIMULATED_RESOURCE_CONFIGURATION_UPDATED",
  },
  { value: "REMEDIATION_PROPOSED_SIMULATED", label: "REMEDIATION_PROPOSED_SIMULATED" },
  { value: "REMEDIATION_APPROVED_SIMULATED", label: "REMEDIATION_APPROVED_SIMULATED" },
  { value: "REMEDIATION_REJECTED_SIMULATED", label: "REMEDIATION_REJECTED_SIMULATED" },
  { value: "REMEDIATION_SIMULATION_APPLIED", label: "REMEDIATION_SIMULATION_APPLIED" },
  { value: "SETTINGS_PREFERENCES_UPDATED", label: "SETTINGS_PREFERENCES_UPDATED" },
  { value: "FINDING_TRIAGED", label: "FINDING_TRIAGED" },
  { value: "DEMO_SESSION_INITIALIZED", label: "DEMO_SESSION_INITIALIZED" },
  { value: "SIMULATION_INVENTORY_LOADED", label: "SIMULATION_INVENTORY_LOADED" },
  { value: "AWS_CONNECTION_CHECK", label: "AWS_CONNECTION_CHECK" },
  { value: "SCAN_RECORD_ARCHIVED", label: "SCAN_RECORD_ARCHIVED" },
];

const SENSITIVE_KEY_PARTS = [
  "password",
  "password_hash",
  "secret",
  "token",
  "jwt",
  "bearer",
  "authorization",
  "credential",
  "passphrase",
  "session_id",
  "api_key",
  "x-api-key",
  "x_api_key",
  "private_key",
];

function sanitizeTextForDisplay(value: string): string {
  return value
    .replace(/\beyJ[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{4,}(?:\.[A-Za-z0-9_-]*)?\b/g, "[REDACTED_JWT]")
    .replace(/\bBearer\s+[A-Za-z0-9\-._~+/]+=*/gi, "Bearer [REDACTED]");
}

function sanitizeDisplayMetadata(value: unknown): unknown {
  if (Array.isArray(value)) {
    return value.map((item) => sanitizeDisplayMetadata(item));
  }
  if (value && typeof value === "object") {
    const cleaned: Record<string, unknown> = {};
    for (const [key, val] of Object.entries(value as Record<string, unknown>)) {
      const lower = key.toLowerCase();
      const norm = lower.replace(/-/g, "_");
      if (SENSITIVE_KEY_PARTS.some((part) => lower.includes(part) || norm.includes(part))) {
        continue;
      }
      cleaned[key] = sanitizeDisplayMetadata(val);
    }
    return cleaned;
  }
  if (typeof value === "string") {
    return sanitizeTextForDisplay(value);
  }
  return value;
}

export function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [entityType, setEntityType] = useState("ALL");
  const [actionFilter, setActionFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [selectedLog, setSelectedLog] = useState<AuditLog | null>(null);

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getAuditLogs({
        search: search || undefined,
        entity_type: entityType,
        action: actionFilter,
        status: statusFilter,
        page,
        page_size: pageSize,
      });
      setLogs(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load audit logs."
      );
    } finally {
      setLoading(false);
    }
  }, [search, entityType, actionFilter, statusFilter, page, pageSize]);

  useEffect(() => {
    void fetchLogs();
  }, [fetchLogs]);

  const hasActiveFilters =
    Boolean(search.trim()) ||
    entityType !== "ALL" ||
    actionFilter !== "ALL" ||
    statusFilter !== "ALL";

  const resetFilters = () => {
    setSearch("");
    setEntityType("ALL");
    setActionFilter("ALL");
    setStatusFilter("ALL");
    setPage(1);
  };

  const sanitizedSelectedMetadata = selectedLog
    ? (sanitizeDisplayMetadata(selectedLog.metadata ?? {}) as Record<string, unknown>)
    : {};

  return (
    <div className="space-y-5">
      <div className="cg-card flex flex-col gap-3 rounded-xl p-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="font-display text-base font-bold text-[var(--cg-text)]">
              System &amp; Security Audit Logs
            </h2>
            <SimulatedDataNotice label="LOCAL_SIMULATION · Sanitized Audit Trail" />
          </div>
          <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
            Chronological trail of authentication sessions, unauthorized access
            rejections, simulated resource updates, security assessments, and
            remediation decisions stored in SQLite.
          </p>
        </div>

        {hasActiveFilters && (
          <Button variant="secondary" size="sm" onClick={resetFilters}>
            <RotateCcw className="h-3.5 w-3.5" />
            Clear Filters
          </Button>
        )}
      </div>

      <Card>
        <CardHeader className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <CardTitle className="flex items-center gap-2">
              <ScrollText className="h-4 w-4 text-[var(--cg-primary)]" />
              Audit Trail ({total})
            </CardTitle>
            <span className="inline-flex items-center gap-1.5 text-[11px] text-[var(--cg-text-muted)]">
              <ShieldCheck className="h-3.5 w-3.5 text-[var(--cg-success)]" />
              Sensitive credentials and JWTs are redacted automatically
            </span>
          </div>

          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--cg-text-muted)]" />
              <Input
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
                placeholder="Search action, entity, details..."
                aria-label="Search audit logs"
                className="pl-8 text-xs"
              />
            </div>

            <Select
              value={entityType}
              onChange={(e) => {
                setEntityType(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by entity type"
              className="text-xs"
            >
              {AUDIT_ENTITY_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </Select>

            <Select
              value={actionFilter}
              onChange={(e) => {
                setActionFilter(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by action"
              className="text-xs"
            >
              {AUDIT_ACTION_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </Select>

            <Select
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by status"
              className="text-xs"
            >
              <option value="ALL">All Statuses</option>
              <option value="SUCCESS">Success</option>
              <option value="FAILED">Failed</option>
              <option value="DENIED">Denied</option>
            </Select>
          </div>
        </CardHeader>

        <CardContent>
          {error ? (
            <ErrorState message={error} onRetry={fetchLogs} />
          ) : loading ? (
            <TableLoadingState rows={6} />
          ) : logs.length === 0 ? (
            <EmptyState
              title="No matching audit events"
              description="Clear or adjust filters to inspect the local demonstration audit log."
              actionLabel="Reset Filters"
              onAction={resetFilters}
            />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[var(--cg-border)] text-[11px] uppercase tracking-wider text-[var(--cg-text-muted)]">
                      <th className="pb-3 pr-4 font-semibold">Timestamp</th>
                      <th className="pb-3 pr-4 font-semibold">Actor</th>
                      <th className="pb-3 pr-4 font-semibold">Action</th>
                      <th className="pb-3 pr-4 font-semibold">Resource / Entity</th>
                      <th className="pb-3 pr-4 font-semibold">Activity Details</th>
                      <th className="pb-3 pr-4 font-semibold">Status</th>
                      <th className="pb-3 text-right font-semibold">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--cg-border)]">
                    {logs.map((log) => (
                      <tr
                        key={log.id}
                        className="transition-colors hover:bg-[var(--cg-elevated)]"
                      >
                        <td className="whitespace-nowrap py-3.5 pr-4 text-[var(--cg-text-muted)]">
                          {formatDateTime(log.created_at)}
                        </td>
                        <td className="py-3.5 pr-4">
                          <div className="font-semibold text-[var(--cg-text)]">
                            {log.user_name}
                          </div>
                          {log.user_email && (
                            <div className="text-[11px] text-[var(--cg-text-muted)]">
                              {log.user_email}
                            </div>
                          )}
                        </td>
                        <td className="py-3.5 pr-4 font-mono text-[11px] font-semibold text-[var(--cg-primary)]">
                          {log.action}
                        </td>
                        <td className="py-3.5 pr-4">
                          <Badge variant="default">{log.entity_type}</Badge>
                          <div className="mt-1 font-mono text-[11px] text-[var(--cg-text-muted)]">
                            {log.entity_id}
                          </div>
                        </td>
                        <td className="max-w-md py-3.5 pr-4 text-[var(--cg-text)]">
                          {sanitizeTextForDisplay(log.description)}
                        </td>
                        <td className="py-3.5 pr-4">
                          <StatusBadge status={log.status} />
                        </td>
                        <td className="py-3.5 text-right">
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => setSelectedLog(log)}
                          >
                            <Eye className="h-3.5 w-3.5" />
                            View Details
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
                total={total}
                totalPages={totalPages}
                onPageChange={setPage}
                onPageSizeChange={(nextSize) => {
                  setPageSize(nextSize);
                  setPage(1);
                }}
              />
            </>
          )}
        </CardContent>
      </Card>

      {/* Sanitized Audit Metadata Inspection Modal */}
      <Dialog
        open={Boolean(selectedLog)}
        onOpenChange={(open) => {
          if (!open) setSelectedLog(null);
        }}
      >
        <DialogContent className="max-h-[85vh] max-w-2xl overflow-y-auto">
          {selectedLog && (
            <div className="space-y-4">
              <DialogHeader>
                <div className="flex flex-wrap items-center gap-2 pr-6">
                  <StatusBadge status={selectedLog.status} />
                  <Badge variant="default">{selectedLog.entity_type}</Badge>
                  <Badge variant="muted">LOCAL_SIMULATION</Badge>
                </div>
                <DialogTitle className="mt-1 font-mono text-base">
                  {selectedLog.action}
                </DialogTitle>
                <DialogDescription>
                  {formatDateTime(selectedLog.created_at)} · Actor:{" "}
                  {selectedLog.user_name}
                  {selectedLog.user_email ? ` (${selectedLog.user_email})` : ""} ·
                  Entity: {selectedLog.entity_id}
                </DialogDescription>
              </DialogHeader>

              <div className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs text-[var(--cg-text)]">
                {sanitizeTextForDisplay(selectedLog.description)}
              </div>

              {(Boolean(sanitizedSelectedMetadata.client_ip) ||
                Boolean(sanitizedSelectedMetadata.http_method) ||
                Boolean(sanitizedSelectedMetadata.request_path) ||
                Boolean(sanitizedSelectedMetadata.failure_code) ||
                Boolean(sanitizedSelectedMetadata.failure_reason)) && (
                <div className="grid grid-cols-1 gap-2 rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs sm:grid-cols-2">
                  {Boolean(sanitizedSelectedMetadata.client_ip) && (
                    <div>
                      <span className="text-[10px] uppercase tracking-wider text-[var(--cg-text-muted)]">
                        Client IP
                      </span>
                      <div className="font-mono font-semibold text-[var(--cg-text)]">
                        {String(sanitizedSelectedMetadata.client_ip)}
                      </div>
                    </div>
                  )}
                  {Boolean(sanitizedSelectedMetadata.http_method) &&
                    Boolean(sanitizedSelectedMetadata.request_path) && (
                      <div>
                        <span className="text-[10px] uppercase tracking-wider text-[var(--cg-text-muted)]">
                          Request Target
                        </span>
                        <div className="truncate font-mono font-semibold text-[var(--cg-text)]">
                          {String(sanitizedSelectedMetadata.http_method)}{" "}
                          {String(sanitizedSelectedMetadata.request_path)}
                        </div>
                      </div>
                    )}
                  {(Boolean(sanitizedSelectedMetadata.failure_code) ||
                    Boolean(sanitizedSelectedMetadata.failure_reason)) && (
                    <div className="sm:col-span-2">
                      <span className="text-[10px] uppercase tracking-wider text-[var(--cg-text-muted)]">
                        Failure Classification
                      </span>
                      <div className="font-mono font-semibold text-[var(--cg-critical-text)]">
                        {String(
                          sanitizedSelectedMetadata.failure_code ??
                            sanitizedSelectedMetadata.failure_reason
                        )}
                      </div>
                    </div>
                  )}
                </div>
              )}

              <div>
                <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Sanitized Event Metadata (LOCAL_SIMULATION)
                </h4>
                <pre className="overflow-x-auto rounded-xl border border-[var(--cg-border)] bg-[#0B1220] p-3.5 font-mono text-[11px] text-[#E2E8F0]">
                  {JSON.stringify(sanitizedSelectedMetadata, null, 2)}
                </pre>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
