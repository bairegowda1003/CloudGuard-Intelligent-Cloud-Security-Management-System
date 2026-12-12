import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  Clock,
  Cpu,
  Eye,
  History,
  Info,
  Play,
  Search,
  Server,
  ShieldCheck,
} from "lucide-react";
import { Badge, SeverityBadge, StatusBadge } from "@/components/ui/badge";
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
import { formatDateTime, formatShortDate, RESOURCE_TYPE_LABELS } from "@/lib/utils";
import { api } from "@/services/api";
import type {
  AssessmentRunResponse,
  RuleCatalogueItem,
  ScanRun,
  ScanRunDetail,
} from "@/types/api";

function formatDuration(seconds: number | null): string {
  if (seconds === null) return "In progress / N/A";
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return mins > 0 ? `${mins}m ${secs}s` : `${secs}s`;
}

export function ScanHistoryPage() {
  const [activeTab, setActiveTab] = useState<"scans" | "rules">("scans");

  const [scans, setScans] = useState<ScanRun[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [typeFilter, setTypeFilter] = useState("ALL");
  const [sourceFilter, setSourceFilter] = useState("ALL");

  const [scopeType, setScopeType] = useState("ALL");
  const [runningAssessment, setRunningAssessment] = useState(false);
  const [assessmentResult, setAssessmentResult] =
    useState<AssessmentRunResponse | null>(null);
  const [assessmentError, setAssessmentError] = useState<string | null>(null);

  const [rules, setRules] = useState<RuleCatalogueItem[]>([]);
  const [rulesLoading, setRulesLoading] = useState(true);
  const [rulesError, setRulesError] = useState<string | null>(null);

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
        scan_source: sourceFilter,
        page: 1,
        page_size: 30,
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
  }, [search, statusFilter, typeFilter, sourceFilter]);

  const fetchRules = useCallback(async () => {
    setRulesLoading(true);
    setRulesError(null);
    try {
      const res = await api.getAssessmentRules();
      setRules(res.rules);
    } catch (err) {
      setRulesError(
        err instanceof Error
          ? err.message
          : "Failed to load registered assessment rules."
      );
    } finally {
      setRulesLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchScans();
  }, [fetchScans]);

  useEffect(() => {
    void fetchRules();
  }, [fetchRules]);

  const handleRunAssessment = async () => {
    setRunningAssessment(true);
    setAssessmentError(null);
    setAssessmentResult(null);
    try {
      const result = await api.runAssessment({
        resource_type: scopeType === "ALL" ? undefined : scopeType,
      });
      setAssessmentResult(result);
      await fetchScans();
    } catch (err) {
      setAssessmentError(
        err instanceof Error
          ? err.message
          : "Unable to execute simulated security assessment."
      );
    } finally {
      setRunningAssessment(false);
    }
  };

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
      <div className="cg-card flex flex-col gap-3 rounded-xl p-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="font-display text-base font-bold text-[var(--cg-text)]">
              Security Assessment &amp; Scan History
            </h2>
            <SimulatedDataNotice label="LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION" />
          </div>
          <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
            Run the Python rule-based security assessment engine against local
            simulated resource configurations in SQLite, or inspect historical scan
            records.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Select
            value={scopeType}
            onChange={(e) => setScopeType(e.target.value)}
            aria-label="Assessment resource scope"
            className="h-9 text-xs"
          >
            <option value="ALL">All Resource Categories</option>
            <option value="S3_BUCKET">S3 Buckets</option>
            <option value="IAM_USER">IAM Users</option>
            <option value="IAM_POLICY">IAM Policies</option>
            <option value="EC2_INSTANCE">EC2 Instances</option>
            <option value="SECURITY_GROUP">Security Groups</option>
          </Select>

          <Button disabled={runningAssessment} onClick={handleRunAssessment}>
            <Play className="h-3.5 w-3.5" />
            {runningAssessment ? "Running Assessment..." : "Run Assessment"}
          </Button>
        </div>
      </div>

      {assessmentResult && (
        <div className="flex items-start gap-3 rounded-xl border border-[var(--cg-success)]/40 bg-[var(--cg-success)]/10 p-3.5 text-xs text-[var(--cg-text)]">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[var(--cg-success)]" />
          <div className="space-y-1">
            <div className="font-semibold">
              Assessment {assessmentResult.scan_name} completed ({assessmentResult.environment_notice})
            </div>
            <div className="text-[var(--cg-text-muted)]">
              Evaluated <strong className="text-[var(--cg-text)]">{assessmentResult.total_resources}</strong> resources and{" "}
              <strong className="text-[var(--cg-text)]">{assessmentResult.total_rules_evaluated}</strong> rule checks ·{" "}
              <strong className="text-[var(--cg-text)]">{assessmentResult.total_findings}</strong> issues detected (
              {assessmentResult.new_findings_count} new, {assessmentResult.updated_findings_count} re-detected,{" "}
              {assessmentResult.resolved_findings_count} resolved, {assessmentResult.not_assessed_count} not assessed).
            </div>
          </div>
        </div>
      )}

      {assessmentError && (
        <div
          role="alert"
          className="flex items-start gap-3 rounded-xl border border-[var(--cg-critical)]/40 bg-[var(--cg-critical)]/10 p-3.5 text-xs text-[var(--cg-critical)]"
        >
          <Info className="mt-0.5 h-4 w-4 shrink-0" />
          <div>{assessmentError}</div>
        </div>
      )}

      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setActiveTab("scans")}
          className={`inline-flex items-center gap-2 rounded-lg border px-3.5 py-1.5 text-xs font-semibold transition-colors ${
            activeTab === "scans"
              ? "border-[var(--cg-primary)] bg-[var(--cg-primary)] text-[#FFFFFF]"
              : "border-[var(--cg-border)] bg-[var(--cg-surface)] text-[var(--cg-text-muted)] hover:text-[var(--cg-text)]"
          }`}
        >
          <History className="h-3.5 w-3.5" />
          Scan History ({total})
        </button>

        <button
          type="button"
          onClick={() => setActiveTab("rules")}
          className={`inline-flex items-center gap-2 rounded-lg border px-3.5 py-1.5 text-xs font-semibold transition-colors ${
            activeTab === "rules"
              ? "border-[var(--cg-primary)] bg-[var(--cg-primary)] text-[#FFFFFF]"
              : "border-[var(--cg-border)] bg-[var(--cg-surface)] text-[var(--cg-text-muted)] hover:text-[var(--cg-text)]"
          }`}
        >
          <Cpu className="h-3.5 w-3.5" />
          Assessment Rules ({rules.length})
        </button>
      </div>

      {activeTab === "scans" ? (
        <Card>
          <CardHeader className="gap-3 xl:flex-row xl:items-center xl:justify-between">
            <CardTitle className="flex items-center gap-2">
              <History className="h-4 w-4 text-[var(--cg-primary)]" />
              Recorded Scan Runs ({total})
            </CardTitle>

            <div className="flex flex-wrap items-center gap-2.5">
              <div className="relative w-full sm:w-52">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--cg-text-muted)]" />
                <Input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search scan ID or type..."
                  className="pl-8 text-xs"
                />
              </div>

              <Select
                value={sourceFilter}
                onChange={(e) => setSourceFilter(e.target.value)}
                aria-label="Filter by scan source"
                className="text-xs"
              >
                <option value="ALL">All Sources</option>
                <option value="ASSESSMENT_ENGINE">Assessment Engine</option>
                <option value="SEEDED">Seeded Snapshots</option>
              </Select>

              <Select
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value)}
                aria-label="Filter by scan type"
                className="text-xs"
              >
                <option value="ALL">All Scan Types</option>
                <option value="Rule Engine">Rule Engine</option>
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
                <option value="RUNNING">Running</option>
                <option value="FAILED">Failed</option>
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
                description="Clear filters or run a simulated assessment to inspect results."
                actionLabel="Reset Filters"
                onAction={() => {
                  setSearch("");
                  setStatusFilter("ALL");
                  setTypeFilter("ALL");
                  setSourceFilter("ALL");
                }}
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[var(--cg-border)] text-[11px] uppercase tracking-wider text-[var(--cg-text-muted)]">
                      <th className="pb-3 pr-4 font-semibold">Scan ID</th>
                      <th className="pb-3 pr-4 font-semibold">Type &amp; Source</th>
                      <th className="pb-3 pr-4 font-semibold">Evaluated</th>
                      <th className="pb-3 pr-4 font-semibold">Findings Breakdown</th>
                      <th className="pb-3 pr-4 font-semibold">Status</th>
                      <th className="pb-3 pr-4 font-semibold">Started</th>
                      <th className="pb-3 pr-4 font-semibold">Completed</th>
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
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="font-semibold text-[var(--cg-text)]">
                              {scan.scan_type}
                            </span>
                            <Badge
                              variant={
                                scan.scan_source === "ASSESSMENT_ENGINE"
                                  ? "info"
                                  : "muted"
                              }
                            >
                              {scan.scan_source === "ASSESSMENT_ENGINE"
                                ? "ENGINE"
                                : "SEEDED"}
                            </Badge>
                          </div>
                          <div className="text-[11px] text-[var(--cg-text-muted)]">
                            {scan.account_name}
                          </div>
                        </td>
                        <td className="py-3.5 pr-4 font-mono text-[var(--cg-text)]">
                          <div>{scan.total_resources} res</div>
                          {scan.total_rules_evaluated > 0 && (
                            <div className="text-[11px] text-[var(--cg-text-muted)]">
                              {scan.total_rules_evaluated} rules
                            </div>
                          )}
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
      ) : (
        <Card>
          <CardHeader className="sm:flex-row sm:items-center sm:justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-[var(--cg-primary)]" />
                Registered Security Detection Rules ({rules.length})
              </CardTitle>
              <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
                Rule-based posture checks executed locally against simulated resource configurations (LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION).
              </p>
            </div>
          </CardHeader>
          <CardContent>
            {rulesError ? (
              <ErrorState message={rulesError} onRetry={fetchRules} />
            ) : rulesLoading ? (
              <TableLoadingState rows={6} />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[var(--cg-border)] text-[11px] uppercase tracking-wider text-[var(--cg-text-muted)]">
                      <th className="pb-3 pr-3 font-semibold">Rule ID</th>
                      <th className="pb-3 pr-3 font-semibold">Rule Name &amp; Description</th>
                      <th className="pb-3 pr-3 font-semibold">Resource Category</th>
                      <th className="pb-3 pr-3 font-semibold">Severity</th>
                      <th className="pb-3 pr-3 font-semibold text-right">Risk</th>
                      <th className="pb-3 text-right font-semibold">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--cg-border)]">
                    {rules.map((rule) => (
                      <tr
                        key={rule.rule_id}
                        className="hover:bg-[var(--cg-elevated)] transition-colors"
                      >
                        <td className="py-3 pr-3 font-mono font-bold text-[var(--cg-primary)]">
                          {rule.rule_id}
                        </td>
                        <td className="max-w-md py-3 pr-3">
                          <div className="font-semibold text-[var(--cg-text)]">
                            {rule.rule_name}
                          </div>
                          <div className="mt-0.5 text-[11px] text-[var(--cg-text-muted)]">
                            {rule.description}
                          </div>
                        </td>
                        <td className="py-3 pr-3">
                          <Badge variant="default">
                            {rule.resource_category === "ALL"
                              ? "All Applicable"
                              : RESOURCE_TYPE_LABELS[rule.resource_category] ??
                                rule.resource_category}
                          </Badge>
                        </td>
                        <td className="py-3 pr-3">
                          <SeverityBadge severity={rule.severity} />
                        </td>
                        <td className="py-3 pr-3 text-right font-mono font-semibold text-[var(--cg-text)]">
                          {rule.risk_score.toFixed(1)}
                        </td>
                        <td className="py-3 text-right">
                          <Badge variant={rule.enabled ? "secure" : "muted"}>
                            {rule.enabled ? "ENABLED" : "DISABLED"}
                          </Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Scan Details Dialog */}
      <Dialog open={detailOpen} onOpenChange={setDetailOpen}>
        <DialogContent className="max-h-[88vh] max-w-3xl overflow-y-auto">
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
                  <Badge
                    variant={
                      selectedScan.scan_source === "ASSESSMENT_ENGINE"
                        ? "info"
                        : "muted"
                    }
                  >
                    {selectedScan.scan_source}
                  </Badge>
                  <StatusBadge status={selectedScan.scan_status} />
                  <SimulatedDataNotice label="LOCAL_SIMULATION" />
                </div>
                <DialogTitle className="mt-1">{selectedScan.scan_type}</DialogTitle>
                <DialogDescription>
                  Account: {selectedScan.account_name} ({selectedScan.account_identifier}) · Region: {selectedScan.region}
                </DialogDescription>
              </DialogHeader>

              <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs">
                  <div className="flex items-center gap-1.5 text-[11px] text-[var(--cg-text-muted)]">
                    <Server className="h-3.5 w-3.5 text-[var(--cg-primary)]" />
                    Resources
                  </div>
                  <div className="mt-1 font-display text-lg font-bold text-[var(--cg-text)]">
                    {selectedScan.total_resources}
                  </div>
                </div>

                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs">
                  <div className="flex items-center gap-1.5 text-[11px] text-[var(--cg-text-muted)]">
                    <Cpu className="h-3.5 w-3.5 text-[var(--cg-primary)]" />
                    Rules Checked
                  </div>
                  <div className="mt-1 font-display text-lg font-bold text-[var(--cg-text)]">
                    {selectedScan.total_rules_evaluated}
                  </div>
                </div>

                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs">
                  <div className="flex items-center gap-1.5 text-[11px] text-[var(--cg-text-muted)]">
                    <Clock className="h-3.5 w-3.5 text-[var(--cg-primary)]" />
                    Duration
                  </div>
                  <div className="mt-1 font-display text-lg font-bold text-[var(--cg-text)]">
                    {formatDuration(selectedScan.duration_seconds)}
                  </div>
                </div>

                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs">
                  <div className="text-[11px] text-[var(--cg-text-muted)]">
                    Not Assessed Checks
                  </div>
                  <div className="mt-1 font-display text-lg font-bold text-[var(--cg-warning-text)]">
                    {selectedScan.not_assessed_count}
                  </div>
                </div>
              </div>

              {selectedScan.scan_source === "ASSESSMENT_ENGINE" && (
                <div className="grid grid-cols-3 gap-2.5 rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-center text-xs">
                  <div>
                    <div className="text-[10px] uppercase text-[var(--cg-text-muted)]">New Findings</div>
                    <div className="font-mono text-base font-bold text-[var(--cg-primary)]">
                      {selectedScan.new_findings_count}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] uppercase text-[var(--cg-text-muted)]">Re-Detected</div>
                    <div className="font-mono text-base font-bold text-[var(--cg-text)]">
                      {selectedScan.updated_findings_count}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] uppercase text-[var(--cg-text-muted)]">Auto-Resolved</div>
                    <div className="font-mono text-base font-bold text-[var(--cg-success)]">
                      {selectedScan.resolved_findings_count}
                    </div>
                  </div>
                </div>
              )}

              <div className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3.5">
                <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Severity Summary ({selectedScan.total_findings} total)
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

              <div>
                <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Findings Linked or Updated in Scan ({selectedScan.findings.length})
                </h4>
                {selectedScan.findings.length === 0 ? (
                  <div className="rounded-lg border border-dashed border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3.5 text-xs text-[var(--cg-text-muted)]">
                    No findings recorded or updated during this snapshot.
                  </div>
                ) : (
                  <div className="max-h-64 space-y-2 overflow-y-auto pr-1">
                    {selectedScan.findings.map((finding) => (
                      <div
                        key={finding.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] px-3 py-2 text-xs"
                      >
                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="font-mono font-bold text-[var(--cg-primary)]">
                              {finding.finding_code}
                            </span>
                            {finding.rule_id && (
                              <Badge variant="default" className="px-1.5 py-0 text-[9px]">
                                {finding.rule_id}
                              </Badge>
                            )}
                            {finding.event_type && (
                              <Badge variant="muted" className="px-1.5 py-0 text-[9px]">
                                {finding.event_type.replace(/_/g, " ")}
                              </Badge>
                            )}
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
    </div>
  );
}
