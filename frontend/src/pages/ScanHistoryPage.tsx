import { useCallback, useEffect, useState } from "react";
import { History, Info, Play, Search } from "lucide-react";
import { StatusBadge } from "@/components/ui/badge";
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
import {
  EmptyState,
  ErrorState,
  SimulatedDataNotice,
  TableLoadingState,
} from "@/components/ui/states";
import { formatDateTime } from "@/lib/utils";
import { api } from "@/services/api";
import type { ScanRun } from "@/types/api";

export function ScanHistoryPage() {
  const [scans, setScans] = useState<ScanRun[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [phase2DialogOpen, setPhase2DialogOpen] = useState(false);

  const fetchScans = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getScans({
        search: search || undefined,
        scan_status: statusFilter,
        page: 1,
        page_size: 25,
      });
      setScans(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load scan history."
      );
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter]);

  useEffect(() => {
    void fetchScans();
  }, [fetchScans]);

  return (
    <div className="space-y-5">
      <div className="cg-card flex flex-col gap-3 rounded-xl p-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="font-display text-base font-bold text-[var(--cg-text)]">
              Security Scan History
            </h2>
            <SimulatedDataNotice label="Seeded Historical Snapshots" />
          </div>
          <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
            Historical demonstration scan records stored in SQLite. Live AWS
            scanning rules will be implemented in Phase 2.
          </p>
        </div>

        <Button onClick={() => setPhase2DialogOpen(true)}>
          <Play className="h-3.5 w-3.5" />
          Scan Now (Phase 2)
        </Button>
      </div>

      <div className="flex items-start gap-3 rounded-xl border border-[var(--cg-primary)]/30 bg-[var(--cg-surface)] p-3.5 text-xs text-[var(--cg-text-muted)]">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-[var(--cg-primary)]" />
        <div>
          <span className="font-semibold text-[var(--cg-text)]">
            Phase 1 Boundary Notice:
          </span>{" "}
          The automated cloud security scanning engine (S3, IAM, and EC2/Security
          Group rule evaluation) is scheduled for Phase 2. Records shown below
          are deterministic demonstration snapshots.
        </div>
      </div>

      <Card>
        <CardHeader className="gap-3 sm:flex-row sm:items-center sm:justify-between">
          <CardTitle className="flex items-center gap-2">
            <History className="h-4 w-4 text-[var(--cg-primary)]" />
            Recorded Scan Runs ({total})
          </CardTitle>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="relative w-full sm:w-60">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--cg-text-muted)]" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search scan ID or type..."
                className="pl-8 text-xs"
              />
            </div>

            <Select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              aria-label="Filter by scan status"
              className="text-xs"
            >
              <option value="ALL">All Statuses</option>
              <option value="COMPLETED">Completed</option>
            </Select>
          </div>
        </CardHeader>

        <CardContent>
          {error ? (
            <ErrorState message={error} onRetry={fetchScans} />
          ) : loading ? (
            <TableLoadingState rows={4} />
          ) : scans.length === 0 ? (
            <EmptyState
              title="No scan records match your search"
              description="Clear the search filter to inspect the seeded historical scan records."
              actionLabel="Reset Search"
              onAction={() => {
                setSearch("");
                setStatusFilter("ALL");
              }}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-[var(--cg-border)] text-[11px] uppercase tracking-wider text-[var(--cg-text-muted)]">
                    <th className="pb-3 pr-4 font-semibold">Scan ID</th>
                    <th className="pb-3 pr-4 font-semibold">Scan Type</th>
                    <th className="pb-3 pr-4 font-semibold">Resources</th>
                    <th className="pb-3 pr-4 font-semibold">Findings Breakdown</th>
                    <th className="pb-3 pr-4 font-semibold">Status</th>
                    <th className="pb-3 pr-4 font-semibold">Started Time</th>
                    <th className="pb-3 font-semibold">Completed Time</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--cg-border)]">
                  {scans.map((scan) => (
                    <tr
                      key={scan.id}
                      className="hover:bg-[var(--cg-elevated)] transition-colors"
                    >
                      <td className="py-3.5 pr-4 font-mono font-bold text-[var(--cg-primary)]">
                        {scan.scan_name}
                      </td>
                      <td className="py-3.5 pr-4">
                        <div className="font-semibold text-[var(--cg-text)]">
                          {scan.scan_type}
                        </div>
                        <div className="text-[11px] text-[var(--cg-text-muted)]">
                          {scan.account_name}
                        </div>
                      </td>
                      <td className="py-3.5 pr-4 font-mono font-semibold text-[var(--cg-text)]">
                        {scan.total_resources}
                      </td>
                      <td className="py-3.5 pr-4">
                        <div className="flex flex-wrap items-center gap-1.5 font-mono text-[11px]">
                          <span className="font-bold text-[var(--cg-text)]">
                            {scan.total_findings} total
                          </span>
                          <span className="text-[var(--cg-critical)]">
                            · {scan.critical_findings}C
                          </span>
                          <span className="text-[var(--cg-warning-text)]">
                            · {scan.high_findings}H
                          </span>
                          <span className="text-[var(--cg-primary)]">
                            · {scan.medium_findings}M
                          </span>
                          <span className="text-[var(--cg-accent-text)]">
                            · {scan.low_findings}L
                          </span>
                        </div>
                      </td>
                      <td className="py-3.5 pr-4">
                        <StatusBadge status={scan.scan_status} />
                      </td>
                      <td className="py-3.5 pr-4 text-[var(--cg-text-muted)]">
                        {formatDateTime(scan.started_at)}
                      </td>
                      <td className="py-3.5 text-[var(--cg-text-muted)]">
                        {formatDateTime(scan.completed_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      <Dialog open={phase2DialogOpen} onOpenChange={setPhase2DialogOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Scanning Engine Reserved for Phase 2</DialogTitle>
            <DialogDescription>
              No scan was triggered. CloudGuard Phase 1 does not include live
              resource scanning.
            </DialogDescription>
          </DialogHeader>
          <div className="mt-4 space-y-3 text-xs leading-relaxed text-[var(--cg-text-muted)]">
            <p>
              In <strong className="text-[var(--cg-text)]">Phase 2</strong>, this action
              will invoke the CloudGuard security assessment engine to inspect S3
              buckets, IAM users/policies, EC2 instances, and Security Groups.
            </p>
            <p>
              For Phase 1 verification, all historical scan runs displayed in
              this table are read directly from seeded SQLite records.
            </p>
          </div>
          <div className="mt-5 flex justify-end">
            <Button onClick={() => setPhase2DialogOpen(false)}>Understood</Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
