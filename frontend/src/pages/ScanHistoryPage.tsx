import { useCallback, useEffect, useState } from "react";
import { Clock, Eye, History, Info, Play, Search, Server } from "lucide-react";
import { SeverityBadge, StatusBadge } from "@/components/ui/badge";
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
import { formatDateTime, formatShortDate } from "@/lib/utils";
import { api } from "@/services/api";
import type { ScanRun, ScanRunDetail } from "@/types/api";

function formatDuration(seconds: number | null): string {
  if (seconds === null) return "In progress / N/A";
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return mins > 0 ? `${mins}m ${secs}s` : `${secs}s`;
}

export function ScanHistoryPage() {
  const [scans, setScans] = useState<ScanRun[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [typeFilter, setTypeFilter] = useState("ALL");
  const [phase2DialogOpen, setPhase2DialogOpen] = useState(false);

  const [detailOpen, setDetailOpen] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [selectedScan, setSelectedScan] = useState<ScanRunDetail | null>(null);

  const fetchScans = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getScans({
        search: search || undefined,
        scan_status: statusFilter,
        scan_type: typeFilter,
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
  }, [search, statusFilter, typeFilter]);

  useEffect(() => {
    void fetchScans();
  }, [fetchScans]);

  const openScanDetail = async (scanId: number) => {
    setDetailOpen(true);
    setDetailLoading(true);
    setDetailError(null);
    setSelectedScan(null);
    try {
      const detail = await api.getScanDetail(scanId);
      setSelectedScan(detail);
    } catch (err) {
      setDetailError(
        err instanceof Error ? err.message : "Failed to load scan details."
      );
    } finally {
      setDetailLoading(false);
    }
  };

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
            scanning rules remain disabled in local simulation mode.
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
            Simulation Boundary Notice:
          </span>{" "}
          The automated cloud security scanning engine (live S3, IAM, and
          EC2/Security Group evaluation) is scheduled for a future cloud-connector
          phase. Records shown below are deterministic SQLite snapshots; select
          any scan run to inspect its full posture breakdown.
        </div>
      </div>

      <Card>
        <CardHeader className="gap-3 lg:flex-row lg:items-center lg:justify-between">
          <CardTitle className="flex items-center gap-2">
            <History className="h-4 w-4 text-[var(--cg-primary)]" />
            Recorded Scan Runs ({total})
          </CardTitle>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="relative w-full sm:w-56">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--cg-text-muted)]" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search scan ID or type..."
                className="pl-8 text-xs"
              />
            </div>

            <Select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              aria-label="Filter by scan type"
              className="text-xs"
            >
              <option value="ALL">All Scan Types</option>
              <option value="Full Posture">Full Posture</option>
              <option value="Comprehensive">Comprehensive</option>
              <option value="IAM">IAM &amp; Network</option>
              <option value="Storage">Storage &amp; Encryption</option>
            </Select>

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
              title="No scan records match your filters"
              description="Clear the search or type filter to inspect the seeded historical scan records."
              actionLabel="Reset Filters"
              onAction={() => {
                setSearch("");
                setStatusFilter("ALL");
                setTypeFilter("ALL");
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
                    <th className="pb-3 pr-4 font-semibold">Completed Time</th>
                    <th className="pb-3 text-right font-semibold">Details</th>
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
                      <td className="py-3.5 pr-4 text-[var(--cg-text-muted)]">
                        {formatDateTime(scan.completed_at)}
                      </td>
                      <td className="py-3.5 text-right">
                        <Button
                          variant="secondary"
                          size="sm"
                          onClick={() => openScanDetail(scan.id)}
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
          )}
        </CardContent>
      </Card>

      {/* Scan Details Dialog */}
      <Dialog open={detailOpen} onOpenChange={setDetailOpen}>
        <DialogContent className="max-h-[88vh] max-w-2xl overflow-y-auto">
          {detailLoading ? (
            <div className="py-8">
              <TableLoadingState rows={4} />
            </div>
          ) : detailError ? (
            <div className="space-y-4">
              <DialogHeader>
                <DialogTitle>Unable to Load Scan Details</DialogTitle>
                <DialogDescription>{detailError}</DialogDescription>
              </DialogHeader>
              <div className="flex justify-end">
                <Button onClick={() => setDetailOpen(false)}>Close</Button>
              </div>
            </div>
          ) : selectedScan ? (
            <div className="space-y-4">
              <DialogHeader>
                <div className="flex flex-wrap items-center gap-2 pr-6">
                  <span className="font-mono text-xs font-bold text-[var(--cg-primary)]">
                    {selectedScan.scan_name}
                  </span>
                  <StatusBadge status={selectedScan.scan_status} />
                  <SimulatedDataNotice label="Simulated Snapshot" />
                </div>
                <DialogTitle className="mt-1">{selectedScan.scan_type}</DialogTitle>
                <DialogDescription>
                  Account: {selectedScan.account_name} ({selectedScan.account_identifier}) · Region: {selectedScan.region}
                </DialogDescription>
              </DialogHeader>

              {/* Timing & Scope Metadata */}
              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs">
                  <div className="flex items-center gap-1.5 text-[11px] text-[var(--cg-text-muted)]">
                    <Server className="h-3.5 w-3.5 text-[var(--cg-primary)]" />
                    Resources Covered
                  </div>
                  <div className="mt-1 font-display text-lg font-bold text-[var(--cg-text)]">
                    {selectedScan.total_resources}
                  </div>
                </div>

                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs">
                  <div className="flex items-center gap-1.5 text-[11px] text-[var(--cg-text-muted)]">
                    <Clock className="h-3.5 w-3.5 text-[var(--cg-primary)]" />
                    Scan Duration
                  </div>
                  <div className="mt-1 font-display text-lg font-bold text-[var(--cg-text)]">
                    {formatDuration(selectedScan.duration_seconds)}
                  </div>
                </div>

                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs">
                  <div className="text-[11px] text-[var(--cg-text-muted)]">
                    Total Findings Recorded
                  </div>
                  <div className="mt-1 font-display text-lg font-bold text-[var(--cg-text)]">
                    {selectedScan.total_findings}
                  </div>
                </div>
              </div>

              {/* Severity Summary Breakdown */}
              <div className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3.5">
                <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Severity Summary
                </div>
                <div className="grid grid-cols-4 gap-2 text-center text-xs">
                  <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)] p-2">
                    <div className="text-[10px] font-semibold text-[var(--cg-critical)]">CRITICAL</div>
                    <div className="mt-0.5 font-mono text-base font-bold text-[var(--cg-text)]">
                      {selectedScan.critical_findings}
                    </div>
                  </div>
                  <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)] p-2">
                    <div className="text-[10px] font-semibold text-[var(--cg-warning-text)]">HIGH</div>
                    <div className="mt-0.5 font-mono text-base font-bold text-[var(--cg-text)]">
                      {selectedScan.high_findings}
                    </div>
                  </div>
                  <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)] p-2">
                    <div className="text-[10px] font-semibold text-[var(--cg-primary)]">MEDIUM</div>
                    <div className="mt-0.5 font-mono text-base font-bold text-[var(--cg-text)]">
                      {selectedScan.medium_findings}
                    </div>
                  </div>
                  <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)] p-2">
                    <div className="text-[10px] font-semibold text-[var(--cg-accent-text)]">LOW</div>
                    <div className="mt-0.5 font-mono text-base font-bold text-[var(--cg-text)]">
                      {selectedScan.low_findings}
                    </div>
                  </div>
                </div>
                <div className="mt-2.5 flex flex-wrap justify-between gap-2 text-[11px] text-[var(--cg-text-muted)]">
                  <span>Started: {formatDateTime(selectedScan.started_at)}</span>
                  <span>Completed: {formatDateTime(selectedScan.completed_at)}</span>
                </div>
              </div>

              {/* Linked Findings List */}
              <div>
                <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Linked SQLite Findings ({selectedScan.findings.length})
                </h4>
                {selectedScan.findings.length === 0 ? (
                  <div className="rounded-lg border border-dashed border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3.5 text-xs text-[var(--cg-text-muted)]">
                    This historical snapshot records aggregate counts only; individual
                    active finding records are attached to the latest comprehensive scan
                    snapshot in SQLite.
                  </div>
                ) : (
                  <div className="max-h-64 space-y-2 overflow-y-auto pr-1">
                    {selectedScan.findings.map((finding) => (
                      <div
                        key={finding.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] px-3 py-2 text-xs"
                      >
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center gap-2">
                            <span className="font-mono font-bold text-[var(--cg-primary)]">
                              {finding.finding_code}
                            </span>
                            <span className="truncate font-semibold text-[var(--cg-text)]">
                              {finding.title}
                            </span>
                          </div>
                          <div className="mt-0.5 text-[11px] text-[var(--cg-text-muted)]">
                            {finding.resource_name} · {finding.category} · Detected{" "}
                            {formatShortDate(finding.detected_at)}
                          </div>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <SeverityBadge severity={finding.severity} />
                          <StatusBadge status={finding.status} />
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="flex justify-end pt-1">
                <Button variant="secondary" onClick={() => setDetailOpen(false)}>
                  Close
                </Button>
              </div>
            </div>
          ) : null}
        </DialogContent>
      </Dialog>

      <Dialog open={phase2DialogOpen} onOpenChange={setPhase2DialogOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Live Cloud Scanning Not Active</DialogTitle>
            <DialogDescription>
              No scan was triggered. CloudGuard runs in Local Simulation mode
              without live AWS, Azure, or GCP connectors.
            </DialogDescription>
          </DialogHeader>
          <div className="mt-4 space-y-3 text-xs leading-relaxed text-[var(--cg-text-muted)]">
            <p>
              In a future cloud-connector phase, this action will invoke the
              CloudGuard security assessment engine to inspect live S3 buckets,
              IAM users/policies, EC2 instances, and Security Groups.
            </p>
            <p>
              Currently, all historical scan runs displayed in this table are
              read directly from seeded SQLite records.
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
