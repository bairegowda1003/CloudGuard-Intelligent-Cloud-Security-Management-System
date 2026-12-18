import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  ClipboardCheck,
  Eye,
  Info,
  Play,
  RefreshCw,
  Search,
  ShieldAlert,
} from "lucide-react";
import {
  Badge,
  PriorityBadge,
  SeverityBadge,
  StatusBadge,
} from "@/components/ui/badge";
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
import {
  EmptyState,
  ErrorState,
  LoadingState,
  SimulatedDataNotice,
  TableLoadingState,
} from "@/components/ui/states";
import { formatDateTime, RESOURCE_TYPE_LABELS } from "@/lib/utils";
import { api } from "@/services/api";
import type {
  ComplianceControl,
  ComplianceFrameworkDetail,
  ComplianceOverview,
} from "@/types/api";

export function CompliancePage() {
  const [overview, setOverview] = useState<ComplianceOverview | null>(null);
  const [frameworkDetail, setFrameworkDetail] =
    useState<ComplianceFrameworkDetail | null>(null);

  const [selectedScanId, setSelectedScanId] = useState<string>("");
  const [selectedFramework, setSelectedFramework] = useState<string>("CIS_AWS");
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [resourceTypeFilter, setResourceTypeFilter] = useState<string>("ALL");
  const [search, setSearch] = useState<string>("");

  const [loadingOverview, setLoadingOverview] = useState<boolean>(true);
  const [loadingControls, setLoadingControls] = useState<boolean>(true);
  const [runningAssessment, setRunningAssessment] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [inspectedControl, setInspectedControl] =
    useState<ComplianceControl | null>(null);

  const parsedScanId = selectedScanId ? Number(selectedScanId) : undefined;

  const loadOverview = useCallback(async () => {
    setLoadingOverview(true);
    setError(null);
    try {
      const data = await api.getComplianceOverview({ scan_id: parsedScanId });
      setOverview(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to load compliance assessment overview."
      );
    } finally {
      setLoadingOverview(false);
    }
  }, [parsedScanId]);

  const loadControls = useCallback(async () => {
    setLoadingControls(true);
    try {
      const detail = await api.getComplianceFrameworkDetail(selectedFramework, {
        scan_id: parsedScanId,
        status: statusFilter,
        resource_type: resourceTypeFilter,
        search: search || undefined,
      });
      setFrameworkDetail(detail);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to load framework controls."
      );
    } finally {
      setLoadingControls(false);
    }
  }, [
    selectedFramework,
    parsedScanId,
    statusFilter,
    resourceTypeFilter,
    search,
  ]);

  useEffect(() => {
    void loadOverview();
  }, [loadOverview]);

  useEffect(() => {
    void loadControls();
  }, [loadControls]);

  const handleRunAssessment = async () => {
    setRunningAssessment(true);
    setNotice(null);
    setError(null);
    try {
      const scan = await api.runAssessment();
      setSelectedScanId(String(scan.id));
      setNotice(
        `Assessment ${scan.scan_name} persisted ${scan.total_rules_evaluated} rule checks (${scan.total_findings} failed, ${scan.not_assessed_count} not assessed).`
      );
      await Promise.all([
        api.getComplianceOverview({ scan_id: scan.id }).then(setOverview),
        api
          .getComplianceFrameworkDetail(selectedFramework, {
            scan_id: scan.id,
            status: statusFilter,
            resource_type: resourceTypeFilter,
            search: search || undefined,
          })
          .then(setFrameworkDetail),
      ]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to run simulated compliance assessment."
      );
    } finally {
      setRunningAssessment(false);
    }
  };

  if (loadingOverview && !overview) {
    return <LoadingState message="Evaluating simulated compliance frameworks..." />;
  }

  if (error && !overview) {
    return <ErrorState message={error} onRetry={loadOverview} />;
  }

  return (
    <div className="space-y-5">
      {/* Top Compliance Header */}
      <div className="cg-card flex flex-col gap-3 rounded-xl p-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="font-display text-base font-bold text-[var(--cg-text)]">
              Simulated Compliance Assessment
            </h2>
            <SimulatedDataNotice label="Partial Coverage · LOCAL_SIMULATION" />
            {overview && (
              <Badge variant={overview.has_persisted_results ? "secure" : "warning"}>
                {overview.has_persisted_results
                  ? `Persisted Scan: ${overview.scan_name}`
                  : "No P6 Check Snapshot Yet"}
              </Badge>
            )}
          </div>
          <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
            Maps the 15 CloudGuard engine rules to selected simulated controls from
            CIS AWS Foundations, AWS FSBP, and NIST CSF. Excludes{" "}
            {overview?.seeded_findings_excluded ?? 0} baseline SEEDED demo findings
            and never counts NOT_ASSESSED checks as PASS.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {overview && overview.available_scans.length > 0 && (
            <Select
              value={selectedScanId || (overview.scan_id ? String(overview.scan_id) : "")}
              onChange={(e) => setSelectedScanId(e.target.value)}
              aria-label="Select historical assessment scan"
              className="w-52 text-xs"
            >
              {overview.available_scans.map((scan) => (
                <option key={scan.id} value={String(scan.id)}>
                  {scan.scan_name}
                  {scan.has_persisted_results ? " (Persisted)" : " (Legacy)"}
                </option>
              ))}
            </Select>
          )}
          <Button
            variant="secondary"
            size="sm"
            onClick={() => {
              void loadOverview();
              void loadControls();
            }}
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </Button>
          <Button
            size="sm"
            disabled={runningAssessment}
            onClick={handleRunAssessment}
          >
            <Play className="h-3.5 w-3.5" />
            {runningAssessment ? "Assessing..." : "Run Assessment"}
          </Button>
        </div>
      </div>

      {notice && (
        <div className="flex items-start gap-2 rounded-xl border border-[var(--cg-success)]/40 bg-[var(--cg-success)]/12 px-4 py-2.5 text-xs font-medium text-[var(--cg-success)]">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {overview && !overview.has_persisted_results && (
        <div className="flex items-start gap-2 rounded-xl border border-[var(--cg-warning)]/40 bg-[var(--cg-warning)]/12 px-4 py-2.5 text-xs text-[var(--cg-warning-text)]">
          <Info className="mt-0.5 h-4 w-4 shrink-0" />
          <span>
            Historical scan {overview.scan_name ?? "selected"} ran before P6 check
            persistence. Showing live dry-run evaluations against SQLite resource
            configs—click <strong>Run Assessment</strong> to persist an immutable
            per-rule snapshot.
          </span>
        </div>
      )}

      {/* Overall Compliance Summary + 3 Framework Summary Cards */}
      {overview && (
        <>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
            <Card>
              <CardContent className="p-3.5">
                <div className="text-[11px] font-medium text-[var(--cg-text-muted)]">
                  Overall Compliance
                </div>
                <div className="mt-1 font-display text-2xl font-bold text-[var(--cg-primary)]">
                  {overview.overall_compliance_percentage.toFixed(1)}%
                </div>
                <div className="mt-0.5 text-[10px] text-[var(--cg-text-muted)]">
                  Across assessed controls
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3.5">
                <div className="text-[11px] font-medium text-[var(--cg-text-muted)]">
                  Assessed Controls
                </div>
                <div className="mt-1 font-display text-2xl font-bold text-[var(--cg-text)]">
                  {overview.assessed_controls} / {overview.total_controls}
                </div>
                <div className="mt-0.5 text-[10px] text-[var(--cg-text-muted)]">
                  {overview.overall_coverage_percentage.toFixed(1)}% checkable coverage
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3.5">
                <div className="text-[11px] font-medium text-[var(--cg-text-muted)]">
                  Compliant
                </div>
                <div className="mt-1 font-display text-2xl font-bold text-[var(--cg-success)]">
                  {overview.compliant_controls}
                </div>
                <div className="mt-0.5 text-[10px] text-[var(--cg-text-muted)]">
                  All mapped checks PASS
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3.5">
                <div className="text-[11px] font-medium text-[var(--cg-text-muted)]">
                  Non-Compliant
                </div>
                <div className="mt-1 font-display text-2xl font-bold text-[var(--cg-critical)]">
                  {overview.non_compliant_controls}
                </div>
                <div className="mt-0.5 text-[10px] text-[var(--cg-text-muted)]">
                  One or more FAIL checks
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3.5">
                <div className="text-[11px] font-medium text-[var(--cg-text-muted)]">
                  Not Assessed
                </div>
                <div className="mt-1 font-display text-2xl font-bold text-[var(--cg-warning)]">
                  {overview.not_assessed_controls}
                </div>
                <div className="mt-0.5 text-[10px] text-[var(--cg-text-muted)]">
                  Excluded from PASS total
                </div>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            {overview.frameworks.map((fw) => {
              const isSelected = selectedFramework === fw.framework_code;
              return (
                <Card
                  key={fw.framework_code}
                  onClick={() => setSelectedFramework(fw.framework_code)}
                  className={`cursor-pointer transition-all hover:border-[var(--cg-primary)]/60 ${
                    isSelected
                      ? "border-[var(--cg-primary)] ring-1 ring-[var(--cg-primary)]/40"
                      : ""
                  }`}
                >
                  <CardHeader className="pb-2">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge variant={isSelected ? "default" : "muted"}>
                            {fw.short_name}
                          </Badge>
                          <Badge variant="info">Partial · Simulated</Badge>
                        </div>
                        <CardTitle className="mt-2 text-sm">
                          {fw.framework_name}
                        </CardTitle>
                        <CardDescription className="mt-0.5 text-[11px]">
                          {fw.version}
                        </CardDescription>
                      </div>
                      <div className="text-right">
                        <div className="font-display text-2xl font-bold text-[var(--cg-text)]">
                          {fw.compliance_percentage.toFixed(1)}%
                        </div>
                        <div className="text-[10px] text-[var(--cg-text-muted)]">
                          Assessed {fw.assessed_controls}/{fw.total_controls}
                        </div>
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-3 pt-1">
                    <div className="h-2 w-full overflow-hidden rounded-full bg-[var(--cg-elevated)]">
                      <div
                        className="h-full rounded-full bg-[var(--cg-primary)] transition-all"
                        style={{
                          width: `${Math.min(100, Math.max(0, fw.compliance_percentage))}%`,
                        }}
                      />
                    </div>

                    <div className="grid grid-cols-3 gap-2 text-center text-xs">
                      <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] px-2 py-1.5">
                        <div className="text-[10px] text-[var(--cg-text-muted)]">
                          Compliant
                        </div>
                        <div className="font-mono font-bold text-[var(--cg-success)]">
                          {fw.compliant_controls}
                        </div>
                      </div>
                      <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] px-2 py-1.5">
                        <div className="text-[10px] text-[var(--cg-text-muted)]">
                          Non-Compliant
                        </div>
                        <div className="font-mono font-bold text-[var(--cg-critical)]">
                          {fw.non_compliant_controls}
                        </div>
                      </div>
                      <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] px-2 py-1.5">
                        <div className="text-[10px] text-[var(--cg-text-muted)]">
                          Not Assessed
                        </div>
                        <div className="font-mono font-bold text-[var(--cg-warning)]">
                          {fw.not_assessed_controls}
                        </div>
                      </div>
                    </div>

                    <p className="text-[11px] text-[var(--cg-text-muted)]">
                      {fw.coverage_note}
                    </p>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </>
      )}

      {/* Control-Level Assessment Table */}
      <Card>
        <CardHeader className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle className="flex items-center gap-2">
                <ClipboardCheck className="h-4 w-4 text-[var(--cg-primary)]" />
                {frameworkDetail
                  ? `${frameworkDetail.framework.framework_name} Controls (${frameworkDetail.total_controls_matched})`
                  : "Framework Control Assessment"}
              </CardTitle>
              <CardDescription className="mt-1 text-xs">
                {frameworkDetail?.assessed_at
                  ? `Evaluated from ${frameworkDetail.scan_name} (${formatDateTime(frameworkDetail.assessed_at)}) · Partial simulated control mapping`
                  : "Select an assessment scan to inspect mapped compliance controls"}
              </CardDescription>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--cg-text-muted)]" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search control ID, title, rule, resource..."
                className="pl-8 text-xs"
              />
            </div>

            <Select
              value={selectedFramework}
              onChange={(e) => setSelectedFramework(e.target.value)}
              aria-label="Filter by compliance framework"
              className="text-xs"
            >
              <option value="CIS_AWS">CIS AWS Foundations</option>
              <option value="AWS_FSBP">AWS FSBP</option>
              <option value="NIST_CSF">NIST CSF</option>
            </Select>

            <Select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              aria-label="Filter by compliance status"
              className="text-xs"
            >
              <option value="ALL">All Compliance Statuses</option>
              <option value="COMPLIANT">Compliant</option>
              <option value="NON_COMPLIANT">Non-Compliant</option>
              <option value="NOT_ASSESSED">Not Assessed</option>
            </Select>

            <Select
              value={resourceTypeFilter}
              onChange={(e) => setResourceTypeFilter(e.target.value)}
              aria-label="Filter by resource type"
              className="text-xs"
            >
              <option value="ALL">All Resource Types</option>
              <option value="S3_BUCKET">S3 Buckets</option>
              <option value="IAM_USER">IAM Users</option>
              <option value="IAM_POLICY">IAM Policies</option>
              <option value="EC2_INSTANCE">EC2 Instances</option>
              <option value="SECURITY_GROUP">Security Groups</option>
            </Select>
          </div>
        </CardHeader>

        <CardContent>
          {loadingControls ? (
            <TableLoadingState rows={6} />
          ) : !frameworkDetail || frameworkDetail.controls.length === 0 ? (
            <EmptyState
              title="No matching compliance controls"
              description="Reset your search or status/resource filters to view all controls for this framework."
              actionLabel="Reset Filters"
              onAction={() => {
                setSearch("");
                setStatusFilter("ALL");
                setResourceTypeFilter("ALL");
              }}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-[var(--cg-border)] text-[11px] uppercase tracking-wider text-[var(--cg-text-muted)]">
                    <th className="pb-3 pr-3 font-semibold">Control</th>
                    <th className="pb-3 pr-3 font-semibold">Domain &amp; Requirement</th>
                    <th className="pb-3 pr-3 font-semibold">Mapped Rules</th>
                    <th className="pb-3 pr-3 font-semibold">Severity</th>
                    <th className="pb-3 pr-3 font-semibold">Status</th>
                    <th className="pb-3 pr-3 font-semibold">Checks (P / F / N/A)</th>
                    <th className="pb-3 pr-3 text-right font-semibold">Pass Rate</th>
                    <th className="pb-3 text-right font-semibold">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--cg-border)]">
                  {frameworkDetail.controls.map((ctrl) => (
                    <tr
                      key={ctrl.control_id}
                      className="transition-colors hover:bg-[var(--cg-elevated)]"
                    >
                      <td className="py-3.5 pr-3 font-mono font-bold text-[var(--cg-primary)]">
                        {ctrl.control_id}
                      </td>
                      <td className="max-w-[300px] py-3.5 pr-3">
                        <div className="font-semibold text-[var(--cg-text)]">
                          {ctrl.title}
                        </div>
                        <div className="mt-0.5 text-[11px] text-[var(--cg-text-muted)]">
                          {ctrl.domain}
                        </div>
                      </td>
                      <td className="py-3.5 pr-3">
                        <div className="flex flex-wrap gap-1">
                          {ctrl.mapped_rules.map((r) => (
                            <Badge key={r.rule_id} variant="muted" className="font-mono">
                              {r.rule_id}
                            </Badge>
                          ))}
                        </div>
                      </td>
                      <td className="py-3.5 pr-3">
                        <SeverityBadge severity={ctrl.severity} />
                      </td>
                      <td className="py-3.5 pr-3">
                        <StatusBadge status={ctrl.status} />
                      </td>
                      <td className="py-3.5 pr-3 font-mono text-[11px]">
                        <span className="font-semibold text-[var(--cg-success)]">
                          {ctrl.passed_checks}P
                        </span>{" "}
                        /{" "}
                        <span className="font-semibold text-[var(--cg-critical)]">
                          {ctrl.failed_checks}F
                        </span>{" "}
                        /{" "}
                        <span className="font-semibold text-[var(--cg-warning)]">
                          {ctrl.not_assessed_checks}N/A
                        </span>
                      </td>
                      <td className="py-3.5 pr-3 text-right font-mono font-bold text-[var(--cg-text)]">
                        {ctrl.assessed_checks > 0
                          ? `${ctrl.check_pass_rate.toFixed(1)}%`
                          : "N/A"}
                      </td>
                      <td className="py-3.5 text-right">
                        <Button
                          variant="secondary"
                          size="sm"
                          onClick={() => setInspectedControl(ctrl)}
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

      {/* Control Detail & Resource Check Inspection Modal */}
      <Dialog
        open={Boolean(inspectedControl)}
        onOpenChange={(open) => {
          if (!open) setInspectedControl(null);
        }}
      >
        <DialogContent className="max-h-[88vh] max-w-3xl overflow-y-auto">
          {inspectedControl && (
            <div className="space-y-4">
              <DialogHeader>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="default" className="font-mono">
                    {inspectedControl.control_id}
                  </Badge>
                  <SeverityBadge severity={inspectedControl.severity} />
                  <StatusBadge status={inspectedControl.status} />
                  <SimulatedDataNotice label="Partial · Simulated Control" />
                </div>
                <DialogTitle className="mt-2">
                  {inspectedControl.title}
                </DialogTitle>
                <DialogDescription>
                  {inspectedControl.domain} · Assessed checks:{" "}
                  {inspectedControl.assessed_checks} /{" "}
                  {inspectedControl.total_checks} · Pass rate:{" "}
                  {inspectedControl.assessed_checks > 0
                    ? `${inspectedControl.check_pass_rate.toFixed(1)}%`
                    : "Not Assessed"}
                </DialogDescription>
              </DialogHeader>

              <p className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3.5 text-xs leading-relaxed text-[var(--cg-text)]">
                {inspectedControl.description}
              </p>

              <div>
                <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Mapped Detection Rules
                </h4>
                <div className="flex flex-wrap gap-2">
                  {inspectedControl.mapped_rules.map((r) => (
                    <Badge key={r.rule_id} variant="info">
                      {r.rule_id} — {r.rule_name}
                    </Badge>
                  ))}
                </div>
              </div>

              <div>
                <h4 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  <ShieldAlert className="h-3.5 w-3.5 text-[var(--cg-primary)]" />
                  Resource-Level Check Results ({inspectedControl.resource_checks.length})
                </h4>
                {inspectedControl.resource_checks.length === 0 ? (
                  <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs text-[var(--cg-text-muted)]">
                    No checks recorded for this control in the selected scan.
                  </div>
                ) : (
                  <div className="space-y-2">
                    {inspectedControl.resource_checks.map((rc) => (
                      <div
                        key={`${rc.resource_id}-${rc.rule_id}`}
                        className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div>
                            <span className="font-semibold text-[var(--cg-text)]">
                              {rc.resource_name}
                            </span>{" "}
                            <span className="text-[11px] text-[var(--cg-text-muted)]">
                              ({RESOURCE_TYPE_LABELS[rc.resource_type] ?? rc.resource_type} · {rc.region})
                            </span>
                          </div>
                          <div className="flex flex-wrap items-center gap-1.5">
                            <Badge variant="muted" className="font-mono">
                              {rc.rule_id}
                            </Badge>
                            {rc.finding_priority && (
                              <PriorityBadge priority={rc.finding_priority} />
                            )}
                            {rc.finding_code && (
                              <Badge variant="info" className="font-mono">
                                {rc.finding_code}
                              </Badge>
                            )}
                            <StatusBadge status={rc.status} />
                          </div>
                        </div>
                        <p className="mt-1.5 text-[11px] text-[var(--cg-text-muted)]">
                          {rc.description}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
