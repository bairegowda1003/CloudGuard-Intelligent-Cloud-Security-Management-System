import { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  ClipboardList,
  Eye,
  Info,
  Play,
  Search,
  ShieldAlert,
  Wrench,
  X,
} from "lucide-react";
import { Badge, PriorityBadge, SeverityBadge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import {
  EmptyState,
  ErrorState,
  SimulatedDataNotice,
  TableLoadingState,
} from "@/components/ui/states";
import { formatDateTime, RESOURCE_TYPE_LABELS } from "@/lib/utils";
import { api } from "@/services/api";
import type { RemediationAction } from "@/types/api";

type TabFilter = "ALL" | "PENDING" | "APPROVED" | "COMPLETED" | "REJECTED";

type PendingConfirmAction =
  | { type: "APPROVE"; item: RemediationAction }
  | { type: "REJECT"; item: RemediationAction }
  | { type: "APPLY_SIMULATION"; item: RemediationAction };

export function RemediationPage() {
  const [items, setItems] = useState<RemediationAction[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [activeTab, setActiveTab] = useState<TabFilter>("ALL");
  const [statusNotice, setStatusNotice] = useState<string | null>(null);

  const [inspectItem, setInspectItem] = useState<RemediationAction | null>(null);
  const [confirmAction, setConfirmAction] = useState<PendingConfirmAction | null>(null);
  const [actionNote, setActionNote] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const fetchRemediations = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getRemediations({ page: 1, page_size: 50 });
      setItems(res.items);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to load remediation records."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchRemediations();
  }, [fetchRemediations]);

  const counts = useMemo(
    () => ({
      ALL: items.length,
      PENDING: items.filter((i) => i.approval_status === "PENDING").length,
      APPROVED: items.filter(
        (i) => i.approval_status === "APPROVED" && i.execution_status !== "SUCCESS"
      ).length,
      COMPLETED: items.filter((i) => i.execution_status === "SUCCESS").length,
      REJECTED: items.filter((i) => i.approval_status === "REJECTED").length,
    }),
    [items]
  );

  const filteredItems = useMemo(() => {
    return items.filter((item) => {
      if (activeTab === "PENDING" && item.approval_status !== "PENDING") return false;
      if (
        activeTab === "APPROVED" &&
        !(item.approval_status === "APPROVED" && item.execution_status !== "SUCCESS")
      ) {
        return false;
      }
      if (activeTab === "COMPLETED" && item.execution_status !== "SUCCESS") return false;
      if (activeTab === "REJECTED" && item.approval_status !== "REJECTED") return false;

      if (search.trim()) {
        const q = search.toLowerCase();
        return (
          item.proposed_action.toLowerCase().includes(q) ||
          item.finding_code.toLowerCase().includes(q) ||
          item.resource_name.toLowerCase().includes(q) ||
          item.finding_title.toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [items, activeTab, search]);

  const openConfirmModal = (action: PendingConfirmAction) => {
    setSubmitError(null);
    setActionNote("");
    setConfirmAction(action);
  };

  const handleConfirmExecution = async () => {
    if (!confirmAction) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      let updated: RemediationAction;
      if (confirmAction.type === "APPROVE") {
        updated = await api.decideRemediation(
          confirmAction.item.id,
          "APPROVED",
          actionNote.trim() || undefined
        );
        setStatusNotice(
          `Approved simulated remediation REM-${String(updated.id).padStart(3, "0")} (${updated.finding_code}) in SQLite and logged to Audit Logs. No live cloud changes were made.`
        );
      } else if (confirmAction.type === "REJECT") {
        updated = await api.decideRemediation(
          confirmAction.item.id,
          "REJECTED",
          actionNote.trim() || undefined
        );
        setStatusNotice(
          `Rejected simulated remediation REM-${String(updated.id).padStart(3, "0")} (${updated.finding_code}) in SQLite and logged to Audit Logs.`
        );
      } else {
        updated = await api.applyRemediationSimulation(
          confirmAction.item.id,
          actionNote.trim() || undefined
        );
        setStatusNotice(
          `Applied simulated remediation REM-${String(updated.id).padStart(3, "0")} (${updated.finding_code}) in SQLite only and recorded audit trail. No real AWS, Azure, or GCP resources were modified.`
        );
      }

      setItems((prev) => prev.map((it) => (it.id === updated.id ? updated : it)));
      setConfirmAction(null);
    } catch (err) {
      setSubmitError(
        err instanceof Error ? err.message : "Failed to persist remediation update."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="cg-card flex flex-col gap-3 rounded-xl p-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="font-display text-base font-bold text-[var(--cg-text)]">
              Remediation Centre
            </h2>
            <SimulatedDataNotice label="Local Simulation Workflow" />
          </div>
          <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
            Administrator-approved remediation workflow persisted in SQLite with
            audit logging. All actions operate strictly on simulated local records.
          </p>
        </div>
      </div>

      <div className="flex items-start gap-3 rounded-xl border border-[var(--cg-warning)]/40 bg-[var(--cg-warning)]/12 p-3.5 text-xs text-[var(--cg-text)]">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-[var(--cg-warning-text)]" />
        <div>
          <span className="font-semibold">Simulated Remediation Boundary:</span>{" "}
          Approving, rejecting, or applying remediation actions updates local SQLite
          workflow state and creates an entry in Audit Logs. No live AWS, Azure, or
          GCP infrastructure is contacted or altered.
          {statusNotice && (
            <div className="mt-1.5 font-semibold text-[var(--cg-primary)]">
              {statusNotice}
            </div>
          )}
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {(
          [
            ["ALL", "All Actions"],
            ["PENDING", "Pending Approval"],
            ["APPROVED", "Approved Queue"],
            ["COMPLETED", "Simulated Applied"],
            ["REJECTED", "Rejected Actions"],
          ] as const
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setActiveTab(key)}
            className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors ${
              activeTab === key
                ? "border-[var(--cg-primary)] bg-[var(--cg-primary)] text-[#FFFFFF]"
                : "border-[var(--cg-border)] bg-[var(--cg-surface)] text-[var(--cg-text-muted)] hover:text-[var(--cg-text)]"
            }`}
          >
            {label} ({counts[key]})
          </button>
        ))}
      </div>

      <Card>
        <CardHeader className="gap-3 sm:flex-row sm:items-center sm:justify-between">
          <CardTitle className="flex items-center gap-2">
            <Wrench className="h-4 w-4 text-[var(--cg-primary)]" />
            Remediation Queue ({filteredItems.length})
          </CardTitle>

          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--cg-text-muted)]" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search finding or resource..."
              className="pl-8 text-xs"
            />
          </div>
        </CardHeader>

        <CardContent>
          {error ? (
            <ErrorState message={error} onRetry={fetchRemediations} />
          ) : loading ? (
            <TableLoadingState rows={5} />
          ) : filteredItems.length === 0 ? (
            <EmptyState
              title="No remediation actions in this queue"
              description="Switch tabs or clear your search filter to inspect other simulated remediation records."
              actionLabel="Show All Actions"
              onAction={() => {
                setActiveTab("ALL");
                setSearch("");
              }}
            />
          ) : (
            <div className="space-y-3">
              {filteredItems.map((item) => {
                const remCode = `REM-${String(item.id).padStart(3, "0")}`;
                const isResolvedFinding = item.finding_status === "RESOLVED";
                const isClosedFinding =
                  isResolvedFinding || item.finding_status === "ACCEPTED_RISK";
                return (
                  <div
                    key={item.id}
                    className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)]/70 p-4 transition-colors hover:bg-[var(--cg-elevated)]"
                  >
                    <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                      <div className="space-y-1.5">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded bg-[var(--cg-surface)] px-1.5 py-0.5 font-mono text-[11px] font-bold text-[var(--cg-text-muted)]">
                            {remCode}
                          </span>
                          <span className="font-mono text-xs font-bold text-[var(--cg-primary)]">
                            {item.finding_code}
                          </span>
                          {item.rule_id && (
                            <Badge variant="default" className="font-mono">
                              {item.rule_id}
                            </Badge>
                          )}
                          <Badge
                            variant={
                              item.finding_source === "ENGINE" ? "info" : "muted"
                            }
                          >
                            {item.finding_source ?? "SEEDED"}
                          </Badge>
                          <PriorityBadge priority={item.finding_priority} />
                          <SeverityBadge severity={item.finding_severity} />
                          {typeof item.finding_risk_score === "number" && (
                            <span className="font-mono text-[11px] font-bold text-[var(--cg-text)]">
                              {item.finding_risk_score.toFixed(1)}/10
                            </span>
                          )}
                          <StatusBadge status={item.approval_status} />
                          <StatusBadge status={item.execution_status} />
                          {item.finding_status && (
                            <Badge
                              variant={isClosedFinding ? "secure" : "muted"}
                            >
                              Finding: {item.finding_status.replace(/_/g, " ")}
                            </Badge>
                          )}
                          {isResolvedFinding && (
                            <Badge variant="warning">
                              Finding Resolved – No Action Needed
                            </Badge>
                          )}
                        </div>

                        {isClosedFinding && (
                          <div className="rounded-lg border border-[var(--cg-success)]/35 bg-[var(--cg-success)]/10 px-2.5 py-1.5 text-[11px] text-[var(--cg-success)]">
                            {isResolvedFinding
                              ? "Linked finding is already RESOLVED in SQLite. Historical proposal record is preserved for audit traceability; approval and apply actions are disabled."
                              : "Linked finding is marked ACCEPTED_RISK. Approval and apply actions are disabled."}
                          </div>
                        )}

                        <div className="text-sm font-semibold text-[var(--cg-text)]">
                          {item.proposed_action}
                        </div>

                        <div className="text-xs text-[var(--cg-text-muted)]">
                          Resource:{" "}
                          <span className="font-semibold text-[var(--cg-text)]">
                            {item.resource_name}
                          </span>{" "}
                          ({RESOURCE_TYPE_LABELS[item.resource_type] ?? item.resource_type})
                          · Finding: {item.finding_title}
                        </div>

                        {item.guidance?.why_it_matters && (
                          <div className="text-[11px] leading-relaxed text-[var(--cg-text-muted)]">
                            <span className="font-semibold text-[var(--cg-text)]">
                              Why recommended:
                            </span>{" "}
                            {item.guidance.why_it_matters}
                          </div>
                        )}

                        {item.guidance?.expected_outcome && (
                          <div className="text-[11px] text-[var(--cg-success)]">
                            <span className="font-semibold">Expected outcome:</span>{" "}
                            {item.guidance.expected_outcome}
                          </div>
                        )}

                        {item.execution_result && (
                          <div className="text-[11px] font-medium text-[var(--cg-accent-text)]">
                            Status note: {item.execution_result}
                          </div>
                        )}
                        <div className="text-[11px] text-[var(--cg-text-muted)]">
                          Queued {formatDateTime(item.created_at)}
                          {item.approved_by_name
                            ? ` · Reviewed by ${item.approved_by_name}`
                            : ""}
                          {item.executed_at
                            ? ` · Simulated apply ${formatDateTime(item.executed_at)}`
                            : ""}
                        </div>
                      </div>

                      <div className="flex shrink-0 flex-wrap items-center gap-2">
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => setInspectItem(item)}
                        >
                          <Eye className="h-3.5 w-3.5" />
                          Preview Details
                        </Button>

                        {item.approval_status === "PENDING" && (
                          <>
                            <Button
                              size="sm"
                              variant="secondary"
                              disabled={isClosedFinding}
                              title={
                                isClosedFinding
                                  ? "Finding Resolved – No Action Needed"
                                  : "Approve simulated remediation"
                              }
                              onClick={() =>
                                openConfirmModal({ type: "APPROVE", item })
                              }
                              className="border-[var(--cg-success)]/40 text-[var(--cg-success)] hover:bg-[var(--cg-success)]/12"
                            >
                              <Check className="h-3.5 w-3.5" />
                              Approve
                            </Button>
                            <Button
                              size="sm"
                              variant="destructive"
                              disabled={isClosedFinding}
                              title={
                                isClosedFinding
                                  ? "Finding Resolved – No Action Needed"
                                  : "Reject simulated remediation"
                              }
                              onClick={() =>
                                openConfirmModal({ type: "REJECT", item })
                              }
                            >
                              <X className="h-3.5 w-3.5" />
                              Reject
                            </Button>
                          </>
                        )}

                        {item.approval_status === "APPROVED" &&
                          item.execution_status === "NOT_EXECUTED" && (
                            <Button
                              size="sm"
                              disabled={isClosedFinding}
                              title={
                                isClosedFinding
                                  ? "Finding Resolved – No Action Needed"
                                  : "Apply simulated remediation in local SQLite"
                              }
                              onClick={() =>
                                openConfirmModal({ type: "APPLY_SIMULATION", item })
                              }
                            >
                              <Play className="h-3.5 w-3.5" />
                              Apply Simulated Fix
                            </Button>
                          )}

                        {item.execution_status === "SUCCESS" && (
                          <span className="rounded-lg border border-[var(--cg-success)]/35 bg-[var(--cg-success)]/12 px-3 py-1.5 text-[11px] font-semibold text-[var(--cg-success)]">
                            Simulated Applied
                          </span>
                        )}

                        {item.approval_status === "REJECTED" && (
                          <span className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)] px-3 py-1.5 text-[11px] font-medium text-[var(--cg-text-muted)]">
                            Rejected
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Preview Detail Modal */}
      <Dialog
        open={Boolean(inspectItem)}
        onOpenChange={(open) => {
          if (!open) setInspectItem(null);
        }}
      >
        <DialogContent className="max-h-[88vh] max-w-3xl overflow-y-auto">
          {inspectItem && (
            <div className="space-y-4">
              <DialogHeader>
                <div className="flex flex-wrap items-center gap-2 pr-6">
                  <span className="font-mono text-xs font-bold text-[var(--cg-primary)]">
                    REM-{String(inspectItem.id).padStart(3, "0")} ·{" "}
                    {inspectItem.finding_code}
                  </span>
                  {inspectItem.rule_id && (
                    <Badge variant="default" className="font-mono">
                      {inspectItem.rule_id}
                    </Badge>
                  )}
                  <Badge
                    variant={
                      inspectItem.finding_source === "ENGINE" ? "info" : "muted"
                    }
                  >
                    {inspectItem.finding_source ?? "SEEDED"}
                  </Badge>
                  <PriorityBadge priority={inspectItem.finding_priority} />
                  <SeverityBadge severity={inspectItem.finding_severity} />
                  {typeof inspectItem.finding_risk_score === "number" && (
                    <span className="font-mono text-xs font-bold text-[var(--cg-text)]">
                      Risk: {inspectItem.finding_risk_score.toFixed(1)}/10
                    </span>
                  )}
                  <StatusBadge status={inspectItem.approval_status} />
                  {inspectItem.finding_status && (
                    <Badge
                      variant={
                        inspectItem.finding_status === "RESOLVED"
                          ? "secure"
                          : "muted"
                      }
                    >
                      Finding: {inspectItem.finding_status.replace(/_/g, " ")}
                    </Badge>
                  )}
                </div>
                <DialogTitle className="mt-1">
                  {inspectItem.proposed_action}
                </DialogTitle>
                <DialogDescription>
                  Target Simulated Resource: {inspectItem.resource_name} (
                  {RESOURCE_TYPE_LABELS[inspectItem.resource_type] ??
                    inspectItem.resource_type}
                  ) · Finding: {inspectItem.finding_title}
                </DialogDescription>
              </DialogHeader>

              {inspectItem.finding_status === "RESOLVED" && (
                <div className="flex items-start gap-2 rounded-lg border border-[var(--cg-success)]/40 bg-[var(--cg-success)]/10 p-3 text-xs font-medium text-[var(--cg-success)]">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>
                    Finding Resolved – No Action Needed. This historical proposal is
                    retained for audit visibility; approvals and simulated apply
                    actions are disabled.
                  </span>
                </div>
              )}

              {inspectItem.guidance ? (
                <div className="space-y-3.5 text-xs">
                  <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                    <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3">
                      <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                        <ShieldAlert className="h-3.5 w-3.5 text-[var(--cg-warning)]" />
                        Why Fix Is Recommended
                      </div>
                      <p className="leading-relaxed text-[var(--cg-text)]">
                        {inspectItem.guidance.why_it_matters}
                      </p>
                    </div>
                    <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3">
                      <div className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                        Security Impact
                      </div>
                      <p className="leading-relaxed text-[var(--cg-text)]">
                        {inspectItem.guidance.security_impact}
                      </p>
                    </div>
                  </div>

                  <div>
                    <h4 className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                      <ClipboardList className="h-3.5 w-3.5 text-[var(--cg-primary)]" />
                      Step-by-Step Instructions
                    </h4>
                    <ol className="space-y-1.5 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-[var(--cg-text)]">
                      {inspectItem.guidance.steps.map((step, idx) => (
                        <li key={idx} className="flex items-start gap-2.5">
                          <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[var(--cg-primary)]/15 font-mono text-[10px] font-bold text-[var(--cg-primary)]">
                            {idx + 1}
                          </span>
                          <span className="pt-0.5 leading-relaxed">{step}</span>
                        </li>
                      ))}
                    </ol>
                  </div>

                  <div>
                    <h4 className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                      Before vs After Configuration
                    </h4>
                    <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                      <div className="rounded-lg border border-[var(--cg-critical)]/30 bg-[var(--cg-elevated)] p-3">
                        <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-[var(--cg-critical-text)]">
                          Before (Current Configuration)
                        </div>
                        <pre className="overflow-x-auto font-mono text-[11px] text-[var(--cg-text)]">
                          {JSON.stringify(
                            inspectItem.guidance.current_configuration,
                            null,
                            2
                          )}
                        </pre>
                      </div>
                      <div className="rounded-lg border border-[var(--cg-success)]/35 bg-[var(--cg-elevated)] p-3">
                        <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-[var(--cg-success)]">
                          After (Recommended Configuration)
                        </div>
                        <pre className="overflow-x-auto font-mono text-[11px] text-[var(--cg-text)]">
                          {JSON.stringify(
                            inspectItem.guidance.recommended_configuration,
                            null,
                            2
                          )}
                        </pre>
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                    <div className="rounded-lg border border-[var(--cg-warning)]/35 bg-[var(--cg-warning)]/10 p-3">
                      <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-warning-text)]">
                        <AlertTriangle className="h-3.5 w-3.5" />
                        Operational Warnings
                      </div>
                      <p className="leading-relaxed text-[var(--cg-text)]">
                        {inspectItem.guidance.operational_impact}
                      </p>
                    </div>
                    <div className="rounded-lg border border-[var(--cg-success)]/35 bg-[var(--cg-success)]/10 p-3">
                      <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-success)]">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Expected Outcome
                      </div>
                      <p className="leading-relaxed text-[var(--cg-text)]">
                        {inspectItem.guidance.expected_outcome}
                      </p>
                    </div>
                  </div>

                  {inspectItem.guidance.related_compliance_controls.length > 0 && (
                    <div>
                      <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                        Related Compliance Controls
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {inspectItem.guidance.related_compliance_controls.map(
                          (ctrl) => (
                            <Badge
                              key={`${ctrl.framework_code}-${ctrl.control_id}`}
                              variant="muted"
                              title={ctrl.title}
                            >
                              {ctrl.framework_name}: {ctrl.control_id}
                            </Badge>
                          )
                        )}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs">
                  <div className="font-semibold text-[var(--cg-text)]">
                    Linked Finding
                  </div>
                  <p className="mt-1 text-[var(--cg-text-muted)]">
                    {inspectItem.finding_title}
                  </p>
                </div>
              )}

              <div>
                <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Persisted Proposal Record Metadata
                </h4>
                <pre className="overflow-x-auto rounded-lg border border-[var(--cg-border)] bg-[var(--cg-bg)] p-3 font-mono text-[11px] text-[var(--cg-text)]">
                  {JSON.stringify(inspectItem.action_details, null, 2)}
                </pre>
              </div>

              <div className="rounded-lg border border-[var(--cg-warning)]/40 bg-[var(--cg-warning)]/10 p-3 text-[11px] text-[var(--cg-text-muted)]">
                <strong className="text-[var(--cg-text)]">Simulation Notice:</strong>{" "}
                Approvals and simulated apply actions only record workflow state in
                SQLite. They do not modify live AWS, Azure, or GCP infrastructure and
                do not automatically mark a finding RESOLVED—use Cloud Resources Config
                Editor (where supported) and run a fresh Assessment to resolve findings.
              </div>

              <div className="flex justify-end">
                <Button variant="secondary" onClick={() => setInspectItem(null)}>
                  Close
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Confirmation Modal */}
      <Dialog
        open={Boolean(confirmAction)}
        onOpenChange={(open) => {
          if (!open && !submitting) setConfirmAction(null);
        }}
      >
        <DialogContent className="max-w-md">
          {confirmAction && (
            <div className="space-y-4">
              <DialogHeader>
                <DialogTitle>
                  {confirmAction.type === "APPROVE"
                    ? "Confirm Remediation Approval"
                    : confirmAction.type === "REJECT"
                    ? "Confirm Remediation Rejection"
                    : "Confirm Simulated Remediation Apply"}
                </DialogTitle>
                <DialogDescription>
                  REM-{String(confirmAction.item.id).padStart(3, "0")} ·{" "}
                  {confirmAction.item.finding_code} ·{" "}
                  {confirmAction.item.resource_name}
                </DialogDescription>
              </DialogHeader>

              <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs">
                <div className="flex flex-wrap items-center gap-1.5">
                  <PriorityBadge priority={confirmAction.item.finding_priority} />
                  {confirmAction.item.rule_id && (
                    <Badge variant="default" className="font-mono">
                      {confirmAction.item.rule_id}
                    </Badge>
                  )}
                  <Badge
                    variant={
                      confirmAction.item.finding_source === "ENGINE"
                        ? "info"
                        : "muted"
                    }
                  >
                    {confirmAction.item.finding_source ?? "SEEDED"}
                  </Badge>
                </div>
                <div className="mt-2 font-semibold text-[var(--cg-text)]">
                  {confirmAction.item.proposed_action}
                </div>
                {confirmAction.item.guidance?.operational_impact && (
                  <p className="mt-1.5 text-[11px] text-[var(--cg-text-muted)]">
                    <strong className="text-[var(--cg-text)]">
                      Operational warning:
                    </strong>{" "}
                    {confirmAction.item.guidance.operational_impact}
                  </p>
                )}
              </div>

              <div className="flex items-start gap-2.5 rounded-lg border border-[var(--cg-warning)]/40 bg-[var(--cg-warning)]/12 p-3 text-[11px] text-[var(--cg-text)]">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[var(--cg-warning-text)]" />
                <div>
                  <strong>Local Simulation Only:</strong> Confirming this action
                  persists the status update in SQLite and records an event in Audit
                  Logs. No live AWS, Azure, or GCP resources will be modified, and
                  findings stay OPEN until resource configuration is updated and
                  re-assessed.
                </div>
              </div>

              <div>
                <label
                  htmlFor="remediation-note"
                  className="mb-1.5 block text-xs font-semibold text-[var(--cg-text)]"
                >
                  Administrator Review Note (optional)
                </label>
                <Input
                  id="remediation-note"
                  value={actionNote}
                  onChange={(e) => setActionNote(e.target.value)}
                  placeholder="Enter approval rationale or simulation note..."
                  className="text-xs"
                />
              </div>

              {submitError && (
                <div className="rounded-lg border border-[var(--cg-critical)]/40 bg-[var(--cg-critical)]/10 p-2.5 text-xs text-[var(--cg-critical)]">
                  {submitError}
                </div>
              )}

              <div className="flex justify-end gap-2">
                <Button
                  variant="secondary"
                  disabled={submitting}
                  onClick={() => setConfirmAction(null)}
                >
                  Cancel
                </Button>
                <Button
                  variant={confirmAction.type === "REJECT" ? "destructive" : "default"}
                  disabled={submitting}
                  onClick={handleConfirmExecution}
                >
                  {submitting
                    ? "Saving..."
                    : confirmAction.type === "APPROVE"
                    ? "Confirm Approval"
                    : confirmAction.type === "REJECT"
                    ? "Confirm Rejection"
                    : "Confirm Simulated Apply"}
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
