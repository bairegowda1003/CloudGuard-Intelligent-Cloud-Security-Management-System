import { useCallback, useEffect, useState } from "react";
import { ScrollText, Search } from "lucide-react";
import { Badge, StatusBadge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import {
  EmptyState,
  ErrorState,
  SimulatedDataNotice,
  TableLoadingState,
} from "@/components/ui/states";
import { TablePagination } from "@/components/ui/pagination";
import { formatDateTime } from "@/lib/utils";
import { api } from "@/services/api";
import type { AuditLog } from "@/types/api";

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

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getAuditLogs({
        search: search || undefined,
        entity_type: entityType,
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
  }, [search, entityType, page, pageSize]);

  useEffect(() => {
    void fetchLogs();
  }, [fetchLogs]);

  return (
    <div className="space-y-5">
      <div className="cg-card flex flex-col gap-3 rounded-xl p-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="font-display text-base font-bold text-[var(--cg-text)]">
              System &amp; Security Audit Logs
            </h2>
            <SimulatedDataNotice label="Local Audit Events" />
          </div>
          <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
            Chronological record of seeded workspace initializations, triage
            updates, and preview reviews stored in SQLite.
          </p>
        </div>
      </div>

      <Card>
        <CardHeader className="gap-3 sm:flex-row sm:items-center sm:justify-between">
          <CardTitle className="flex items-center gap-2">
            <ScrollText className="h-4 w-4 text-[var(--cg-primary)]" />
            Audit Trail ({total})
          </CardTitle>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="relative w-full sm:w-64">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--cg-text-muted)]" />
              <Input
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
                placeholder="Search action, entity, details..."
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
              <option value="ALL">All Entities</option>
              <option value="SYSTEM">System</option>
              <option value="CLOUD_ACCOUNT">Cloud Account</option>
              <option value="SCAN_RUN">Scan Run</option>
              <option value="SECURITY_FINDING">Security Finding</option>
              <option value="REMEDIATION_ACTION">Remediation Action</option>
              <option value="CLOUD_INTEGRATION">Cloud Integration</option>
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
              description="Clear filters to inspect the local demonstration audit log."
              actionLabel="Reset Filters"
              onAction={() => {
                setSearch("");
                setEntityType("ALL");
                setPage(1);
              }}
            />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-[var(--cg-border)] text-[11px] uppercase tracking-wider text-[var(--cg-text-muted)]">
                    <th className="pb-3 pr-4 font-semibold">Timestamp</th>
                    <th className="pb-3 pr-4 font-semibold">User</th>
                    <th className="pb-3 pr-4 font-semibold">Action</th>
                    <th className="pb-3 pr-4 font-semibold">Resource / Entity</th>
                    <th className="pb-3 pr-4 font-semibold">Activity Details</th>
                    <th className="pb-3 font-semibold">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--cg-border)]">
                  {logs.map((log) => (
                    <tr
                      key={log.id}
                      className="hover:bg-[var(--cg-elevated)] transition-colors"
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
                        {log.description}
                      </td>
                      <td className="py-3.5">
                        <StatusBadge status={log.status} />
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
    </div>
  );
}
