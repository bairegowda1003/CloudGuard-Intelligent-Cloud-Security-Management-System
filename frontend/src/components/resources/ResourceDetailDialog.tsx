import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Badge, SeverityBadge, StatusBadge } from "@/components/ui/badge";
import { SimulatedDataNotice } from "@/components/ui/states";
import { formatDateTime, RESOURCE_TYPE_LABELS } from "@/lib/utils";
import type { CloudResourceDetail } from "@/types/api";

interface ResourceDetailDialogProps {
  resource: CloudResourceDetail | null;
  loading: boolean;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function ResourceDetailDialog({
  resource,
  loading,
  open,
  onOpenChange,
}: ResourceDetailDialogProps) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        {loading || !resource ? (
          <div className="py-10 text-center text-sm text-[var(--cg-text-muted)]">
            Loading simulated resource details...
          </div>
        ) : (
          <div className="space-y-5">
            <DialogHeader>
              <div className="flex flex-wrap items-center gap-2">
                <SimulatedDataNotice label="Simulated Cloud Resource" />
                <StatusBadge status={resource.security_status} />
              </div>
              <DialogTitle className="mt-2">{resource.resource_name}</DialogTitle>
              <DialogDescription>
                {RESOURCE_TYPE_LABELS[resource.resource_type] ?? resource.resource_type}{" "}
                · {resource.region} · {resource.environment}
              </DialogDescription>
            </DialogHeader>

            <div className="grid grid-cols-1 gap-3 rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-4 text-xs sm:grid-cols-2">
              <div>
                <div className="text-[var(--cg-text-muted)]">Resource Identifier</div>
                <div className="mt-1 break-all font-mono font-medium text-[var(--cg-primary)]">
                  {resource.resource_identifier}
                </div>
              </div>
              <div>
                <div className="text-[var(--cg-text-muted)]">Account / Provider</div>
                <div className="mt-1 font-semibold text-[var(--cg-text)]">
                  {resource.account_name} ({resource.provider})
                </div>
              </div>
              <div>
                <div className="text-[var(--cg-text-muted)]">Last Assessed</div>
                <div className="mt-1 text-[var(--cg-text)]">
                  {formatDateTime(resource.updated_at)}
                </div>
              </div>
              <div>
                <div className="text-[var(--cg-text-muted)]">Open Findings</div>
                <div className="mt-1 font-bold text-[var(--cg-text)]">
                  {resource.open_findings_count}
                </div>
              </div>
            </div>

            <div>
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Simulated Configuration Snapshot
                </h4>
                <div className="flex items-center gap-1.5">
                  <Badge variant={resource.configuration_valid ? "secure" : "warning"}>
                    {resource.configuration_valid
                      ? "Config Validated"
                      : "Config Validation Warning"}
                  </Badge>
                  <Badge variant="muted">LOCAL_SIMULATION</Badge>
                </div>
              </div>
              {resource.validation_errors && resource.validation_errors.length > 0 && (
                <div className="mb-2 rounded-lg border border-[var(--cg-warning)]/40 bg-[var(--cg-warning)]/12 p-2.5 text-[11px] text-[var(--cg-warning-text)]">
                  Validation issues: {resource.validation_errors.join("; ")}
                </div>
              )}
              <pre className="overflow-x-auto rounded-xl border border-[var(--cg-border)] bg-[#0B1220] p-3.5 font-mono text-[11px] text-[#E2E8F0]">
                {JSON.stringify(resource.configuration, null, 2)}
              </pre>
            </div>

            <div>
              <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                Associated Findings ({resource.findings.length})
              </h4>
              {resource.findings.length === 0 ? (
                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs text-[var(--cg-text-muted)]">
                  No findings recorded against this simulated resource.
                </div>
              ) : (
                <div className="space-y-2">
                  {resource.findings.map((f) => (
                    <div
                      key={f.id}
                      className="flex items-center justify-between gap-3 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] px-3 py-2.5 text-xs"
                    >
                      <div className="min-w-0">
                        <span className="font-mono font-semibold text-[var(--cg-primary)]">
                          {f.finding_code}
                        </span>{" "}
                        {f.rule_id && (
                          <Badge variant="default" className="mr-1 px-1.5 py-0 text-[9px]">
                            {f.rule_id}
                          </Badge>
                        )}
                        {f.source && (
                          <Badge
                            variant={f.source === "ENGINE" ? "info" : "muted"}
                            className="mr-1 px-1.5 py-0 text-[9px]"
                          >
                            {f.source}
                          </Badge>
                        )}
                        <span className="font-medium text-[var(--cg-text)]">{f.title}</span>
                      </div>
                      <div className="flex shrink-0 items-center gap-2">
                        <SeverityBadge severity={f.severity} />
                        <StatusBadge status={f.status} />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
