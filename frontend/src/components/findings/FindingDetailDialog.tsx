import { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  ClipboardList,
  Info,
  ShieldAlert,
  Wrench,
} from "lucide-react";
import { Link } from "react-router-dom";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Badge,
  PriorityBadge,
  SeverityBadge,
  StatusBadge,
} from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { SimulatedDataNotice } from "@/components/ui/states";
import { formatDateTime, RESOURCE_TYPE_LABELS } from "@/lib/utils";
import { api } from "@/services/api";
import type { SecurityFindingDetail } from "@/types/api";

interface FindingDetailDialogProps {
  finding: SecurityFindingDetail | null;
  loading: boolean;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onFindingUpdated?: (updated: SecurityFindingDetail) => void;
}

export function FindingDetailDialog({
  finding,
  loading,
  open,
  onOpenChange,
  onFindingUpdated,
}: FindingDetailDialogProps) {
  const [proposing, setProposing] = useState(false);
  const [proposeError, setProposeError] = useState<string | null>(null);
  const [proposeSuccess, setProposeSuccess] = useState<string | null>(null);

  useEffect(() => {
    setProposeError(null);
    setProposeSuccess(null);
  }, [finding?.id, open]);

  const hasPendingProposal = Boolean(
    finding?.remediation_actions.some((r) => r.approval_status === "PENDING")
  );
  const isResolved = finding?.status === "RESOLVED";
  const isAcceptedRisk = finding?.status === "ACCEPTED_RISK";
  const isClosedFinding = isResolved || isAcceptedRisk;

  const handleProposeRemediation = async () => {
    if (!finding) return;
    setProposing(true);
    setProposeError(null);
    setProposeSuccess(null);
    try {
      const created = await api.proposeRemediation(finding.id);
      const refreshed = await api.getFindingDetail(finding.id);
      onFindingUpdated?.(refreshed);
      setProposeSuccess(
        `Queued simulated remediation REM-${String(created.id).padStart(
          3,
          "0"
        )} in PENDING status and recorded Audit Log. Review and approve in Remediation Centre.`
      );
    } catch (err) {
      setProposeError(
        err instanceof Error ? err.message : "Failed to propose remediation."
      );
    } finally {
      setProposing(false);
    }
  };

  const g = finding?.guidance;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[88vh] max-w-3xl overflow-y-auto">
        {loading || !finding ? (
          <div className="py-10 text-center text-sm text-[var(--cg-text-muted)]">
            Loading finding inspection details...
          </div>
        ) : (
          <div className="space-y-5">
            <DialogHeader>
              <div className="flex flex-wrap items-center gap-2 pr-6">
                <span className="font-mono text-xs font-bold text-[var(--cg-primary)]">
                  {finding.finding_code}
                </span>
                {finding.rule_id && (
                  <Badge variant="default">{finding.rule_id}</Badge>
                )}
                <Badge variant={finding.source === "ENGINE" ? "info" : "muted"}>
                  {finding.source === "ENGINE" ? "ENGINE RULE" : "SEEDED"}
                </Badge>
                <PriorityBadge priority={finding.priority} />
                <SeverityBadge severity={finding.severity} />
                <StatusBadge status={finding.status} />
                <SimulatedDataNotice label="Local Simulation" />
              </div>
              <DialogTitle className="mt-2">{finding.title}</DialogTitle>
              <DialogDescription>
                Category: {finding.category} · Finding Risk Score:{" "}
                {finding.risk_score.toFixed(1)} / 10 (
                {finding.priority_label ?? finding.priority ?? "P3"}) · First
                detected {formatDateTime(finding.detected_at)}
                {finding.last_detected_at
                  ? ` · Last detected ${formatDateTime(finding.last_detected_at)}`
                  : ""}
                {finding.resolved_at
                  ? ` · Resolved ${formatDateTime(finding.resolved_at)}`
                  : ""}
              </DialogDescription>
            </DialogHeader>

            <div className="grid grid-cols-1 gap-3 rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-4 text-xs sm:grid-cols-2">
              <div>
                <div className="text-[var(--cg-text-muted)]">
                  Affected Resource (Simulated)
                </div>
                <div className="mt-1 font-semibold text-[var(--cg-text)]">
                  {finding.resource_name}
                </div>
              </div>
              <div>
                <div className="text-[var(--cg-text-muted)]">
                  Resource Type &amp; Region
                </div>
                <div className="mt-1 text-[var(--cg-text)]">
                  {RESOURCE_TYPE_LABELS[finding.resource_type] ??
                    finding.resource_type}{" "}
                  · {finding.resource_region}
                </div>
              </div>
              <div className="sm:col-span-2">
                <div className="text-[var(--cg-text-muted)]">
                  Recorded Scan Snapshot
                </div>
                <div className="mt-1 font-mono font-medium text-[var(--cg-primary)]">
                  {finding.scan_name}
                </div>
              </div>
            </div>

            {/* Technical Description + Contextual Risk Rationale */}
            <div>
              <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                Finding Description
              </h4>
              <p className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3.5 text-xs leading-relaxed text-[var(--cg-text)]">
                {finding.description}
              </p>
            </div>

            {finding.risk_reasons && finding.risk_reasons.length > 0 && (
              <div>
                <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Contextual Risk Score Rationale ({finding.risk_score.toFixed(1)}{" "}
                  / 10 · {finding.priority ?? "P3"})
                </h4>
                <ul className="space-y-1.5 rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3.5 text-xs text-[var(--cg-text)]">
                  {finding.risk_reasons.map((reason, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[var(--cg-primary)]" />
                      <span>{reason}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* P7: Structured Remediation Guidance */}
            {g ? (
              <div className="space-y-4 rounded-xl border border-[var(--cg-primary)]/30 bg-[var(--cg-surface)] p-4">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--cg-border)] pb-2.5">
                  <div className="flex items-center gap-2">
                    <Wrench className="h-4 w-4 text-[var(--cg-primary)]" />
                    <h4 className="font-display text-sm font-bold text-[var(--cg-text)]">
                      Intelligent Remediation Guidance
                    </h4>
                  </div>
                  <Badge variant={g.can_edit_simulated_config ? "info" : "muted"}>
                    {g.can_edit_simulated_config
                      ? "S3 Config Editor + Reassessment"
                      : "Guidance Only"}
                  </Badge>
                </div>

                <div className="grid grid-cols-1 gap-3 text-xs md:grid-cols-2">
                  <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3">
                    <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                      <ShieldAlert className="h-3.5 w-3.5 text-[var(--cg-warning)]" />
                      Why It Matters
                    </div>
                    <p className="leading-relaxed text-[var(--cg-text)]">
                      {g.why_it_matters}
                    </p>
                  </div>
                  <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3">
                    <div className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                      Security Impact
                    </div>
                    <p className="leading-relaxed text-[var(--cg-text)]">
                      {g.security_impact}
                    </p>
                  </div>
                </div>

                <div>
                  <h5 className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                    <ClipboardList className="h-3.5 w-3.5 text-[var(--cg-primary)]" />
                    Step-by-Step Remediation Instructions
                  </h5>
                  <ol className="space-y-1.5 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs text-[var(--cg-text)]">
                    {g.steps.map((step, idx) => (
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
                  <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                    <h5 className="text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                      Current vs Recommended Configuration
                    </h5>
                    {g.is_already_compliant && (
                      <Badge variant="secure">Already Compliant</Badge>
                    )}
                  </div>
                  <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                    <div className="rounded-lg border border-[var(--cg-critical)]/30 bg-[var(--cg-elevated)] p-3">
                      <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-[var(--cg-critical-text)]">
                        Current Configuration (SQLite Snapshot)
                      </div>
                      <pre className="overflow-x-auto font-mono text-[11px] text-[var(--cg-text)]">
                        {JSON.stringify(g.current_configuration, null, 2)}
                      </pre>
                    </div>
                    <div className="rounded-lg border border-[var(--cg-success)]/35 bg-[var(--cg-elevated)] p-3">
                      <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-[var(--cg-success)]">
                        Recommended Secure Configuration
                      </div>
                      <pre className="overflow-x-auto font-mono text-[11px] text-[var(--cg-text)]">
                        {JSON.stringify(g.recommended_configuration, null, 2)}
                      </pre>
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 text-xs md:grid-cols-2">
                  <div className="rounded-lg border border-[var(--cg-warning)]/35 bg-[var(--cg-warning)]/10 p-3">
                    <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-warning-text)]">
                      <AlertTriangle className="h-3.5 w-3.5" />
                      Operational Impact &amp; Warnings
                    </div>
                    <p className="leading-relaxed text-[var(--cg-text)]">
                      {g.operational_impact}
                    </p>
                  </div>
                  <div className="rounded-lg border border-[var(--cg-success)]/35 bg-[var(--cg-success)]/10 p-3">
                    <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-success)]">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Expected Outcome
                    </div>
                    <p className="leading-relaxed text-[var(--cg-text)]">
                      {g.expected_outcome}
                    </p>
                  </div>
                </div>

                {g.related_compliance_controls.length > 0 && (
                  <div>
                    <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                      Related Compliance Controls
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {g.related_compliance_controls.map((ctrl) => (
                        <Badge
                          key={`${ctrl.framework_code}-${ctrl.control_id}`}
                          variant="muted"
                          title={ctrl.title}
                        >
                          {ctrl.framework_name}: {ctrl.control_id}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}

                <div className="flex items-start gap-2 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-2.5 text-[11px] text-[var(--cg-text-muted)]">
                  <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--cg-primary)]" />
                  <span>{g.simulation_notice}</span>
                </div>
              </div>
            ) : (
              <div>
                <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Recommended Remediation (Local Simulation)
                </h4>
                <div className="rounded-xl border border-[var(--cg-success)]/35 bg-[var(--cg-success)]/12 p-3.5 text-xs leading-relaxed text-[var(--cg-text)]">
                  {finding.recommendation}
                </div>
              </div>
            )}

            {/* Linked Remediation Actions + Propose Action */}
            <div className="space-y-3 rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                    Linked Remediation Proposals ({finding.remediation_actions.length})
                  </h4>
                  <p className="mt-0.5 text-[11px] text-[var(--cg-text-muted)]">
                    Proposals enter the Remediation Centre queue in PENDING status
                    and require administrator approval.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Link
                    to="/remediation"
                    onClick={() => onOpenChange(false)}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--cg-primary)] hover:underline"
                  >
                    Remediation Centre
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                  <Button
                    size="sm"
                    disabled={proposing || hasPendingProposal || isClosedFinding}
                    onClick={handleProposeRemediation}
                  >
                    <Wrench className="h-3.5 w-3.5" />
                    {proposing
                      ? "Proposing..."
                      : isResolved
                        ? "Already Resolved"
                        : isAcceptedRisk
                          ? "Accepted Risk"
                          : hasPendingProposal
                            ? "Pending Proposal Exists"
                            : "Propose Remediation"}
                  </Button>
                </div>
              </div>

              {isClosedFinding && (
                <div className="flex items-start gap-2 rounded-lg border border-[var(--cg-success)]/40 bg-[var(--cg-success)]/12 px-3 py-2 text-xs font-medium text-[var(--cg-success)]">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>
                    {isResolved
                      ? "This finding is already resolved. No new remediation proposal is needed."
                      : "This finding is marked as accepted risk. No new remediation proposal is needed."}
                  </span>
                </div>
              )}

              {proposeSuccess && (
                <div className="rounded-lg border border-[var(--cg-success)]/40 bg-[var(--cg-success)]/12 px-3 py-2 text-xs font-medium text-[var(--cg-success)]">
                  {proposeSuccess}
                </div>
              )}
              {proposeError && (
                <div
                  role="alert"
                  className="rounded-lg border border-[var(--cg-critical)]/40 bg-[var(--cg-critical)]/12 px-3 py-2 text-xs font-medium text-[var(--cg-critical)]"
                >
                  {proposeError}
                </div>
              )}

              {finding.remediation_actions.length > 0 ? (
                <div className="space-y-2">
                  {finding.remediation_actions.map((ra) => (
                    <div
                      key={ra.id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)] px-3 py-2 text-xs"
                    >
                      <div className="min-w-0">
                        <span className="font-mono font-bold text-[var(--cg-primary)]">
                          REM-{String(ra.id).padStart(3, "0")}
                        </span>{" "}
                        <span className="font-medium text-[var(--cg-text)]">
                          {ra.proposed_action}
                        </span>
                      </div>
                      <div className="flex shrink-0 items-center gap-1.5">
                        <StatusBadge status={ra.approval_status} />
                        <StatusBadge status={ra.execution_status} />
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-[11px] text-[var(--cg-text-muted)]">
                  No remediation proposals queued yet for this finding.
                </div>
              )}
            </div>

            <div>
              <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                {isResolved
                  ? "Historical Detection Evidence (At Time of Detection)"
                  : finding.source === "ENGINE"
                    ? "Rule Evaluation Evidence (LOCAL_SIMULATION)"
                    : "Seeded Telemetry Evidence"}
              </h4>
              <pre className="overflow-x-auto rounded-xl border border-[var(--cg-border)] bg-[#0B1220] p-3.5 font-mono text-[11px] text-[#E2E8F0]">
                {JSON.stringify(finding.evidence, null, 2)}
              </pre>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
