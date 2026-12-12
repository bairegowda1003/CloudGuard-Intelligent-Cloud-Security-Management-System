import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Badge, PriorityBadge, SeverityBadge, StatusBadge } from "@/components/ui/badge";
import { SimulatedDataNotice } from "@/components/ui/states";
import { formatDateTime, RESOURCE_TYPE_LABELS } from "@/lib/utils";
import type { SecurityFindingDetail } from "@/types/api";

interface FindingDetailDialogProps {
  finding: SecurityFindingDetail | null;
  loading: boolean;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function FindingDetailDialog({
  finding,
  loading,
  open,
  onOpenChange,
}: FindingDetailDialogProps) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        {loading || !finding ? (
          <div className="py-10 text-center text-sm text-[var(--cg-text-muted)]">
            Loading finding inspection details...
          </div>
        ) : (
          <div className="space-y-5">
            <DialogHeader>
              <div className="flex flex-wrap items-center gap-2">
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
                {finding.risk_score.toFixed(1)} / 10 ({finding.priority_label ?? finding.priority ?? "P3"}) · First detected{" "}
                {formatDateTime(finding.detected_at)}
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
                <div className="text-[var(--cg-text-muted)]">Affected Resource (Simulated)</div>
                <div className="mt-1 font-semibold text-[var(--cg-text)]">
                  {finding.resource_name}
                </div>
              </div>
              <div>
                <div className="text-[var(--cg-text-muted)]">Resource Type &amp; Region</div>
                <div className="mt-1 text-[var(--cg-text)]">
                  {RESOURCE_TYPE_LABELS[finding.resource_type] ??
                    finding.resource_type}{" "}
                  · {finding.resource_region}
                </div>
              </div>
              <div className="sm:col-span-2">
                <div className="text-[var(--cg-text-muted)]">Recorded Scan Snapshot</div>
                <div className="mt-1 font-mono font-medium text-[var(--cg-primary)]">
                  {finding.scan_name}
                </div>
              </div>
            </div>

            <div>
              <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                Finding Description &amp; Risk Explanation
              </h4>
              <p className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3.5 text-xs leading-relaxed text-[var(--cg-text)]">
                {finding.description}
              </p>
            </div>

            {finding.risk_reasons && finding.risk_reasons.length > 0 && (
              <div>
                <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Contextual Risk Score Rationale ({finding.risk_score.toFixed(1)} / 10 · {finding.priority ?? "P3"})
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

            <div>
              <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                {finding.source === "ENGINE"
                  ? "Rule Evaluation Evidence (LOCAL_SIMULATION)"
                  : "Seeded Telemetry Evidence"}
              </h4>
              <pre className="overflow-x-auto rounded-xl border border-[var(--cg-border)] bg-[#0B1220] p-3.5 font-mono text-[11px] text-[#E2E8F0]">
                {JSON.stringify(finding.evidence, null, 2)}
              </pre>
            </div>

            <div>
              <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                Recommended Remediation (Local Simulation)
              </h4>
              <div className="rounded-xl border border-[var(--cg-success)]/35 bg-[var(--cg-success)]/12 p-3.5 text-xs leading-relaxed text-[var(--cg-text)]">
                {finding.recommendation}
              </div>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
