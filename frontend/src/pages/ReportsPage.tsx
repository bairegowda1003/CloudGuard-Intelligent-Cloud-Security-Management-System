import { useEffect, useState } from "react";
import {
  Download,
  FileBarChart2,
  FileCheck2,
  FileSpreadsheet,
  Info,
  ShieldCheck,
} from "lucide-react";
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
import { SimulatedDataNotice } from "@/components/ui/states";
import { api } from "@/services/api";
import type { DashboardSummary } from "@/types/api";

interface ReportTemplate {
  id: string;
  title: string;
  description: string;
  format: string;
  scope: string;
  icon: React.ComponentType<{ className?: string }>;
}

const REPORT_TEMPLATES: ReportTemplate[] = [
  {
    id: "security-summary",
    title: "Security Summary Report",
    description:
      "Executive posture score, severity breakdown, and compliance readiness summary across simulated cloud accounts.",
    format: "PDF / JSON (Phase 2)",
    scope: "Executive Overview",
    icon: ShieldCheck,
  },
  {
    id: "resource-assessment",
    title: "Resource Assessment Report",
    description:
      "Inventory-level configuration review across S3 Buckets, IAM Users, IAM Policies, EC2 Instances, and Security Groups.",
    format: "CSV / PDF (Phase 2)",
    scope: "Asset Inventory",
    icon: FileSpreadsheet,
  },
  {
    id: "findings-report",
    title: "Findings Report",
    description:
      "Detailed catalogue of seeded security findings ordered by risk score, category, and remediation guidance.",
    format: "PDF / CSV (Phase 2)",
    scope: "Vulnerability & Misconfiguration",
    icon: FileBarChart2,
  },
  {
    id: "remediation-activity",
    title: "Remediation Activity Report",
    description:
      "Audit trail of administrator approval decisions, preview actions, and change readiness records.",
    format: "PDF / Audit Bundle (Phase 2)",
    scope: "Governance & Operations",
    icon: FileCheck2,
  },
];

export function ReportsPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [selectedReport, setSelectedReport] = useState<ReportTemplate | null>(
    null
  );

  useEffect(() => {
    void api
      .getDashboardSummary()
      .then(setSummary)
      .catch(() => null);
  }, []);

  return (
    <div className="space-y-5">
      <div className="cg-card flex flex-col gap-3 rounded-xl p-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="font-display text-base font-bold text-[var(--cg-text)]">
              Security Reports &amp; Compliance Exports
            </h2>
            <SimulatedDataNotice label="Report Preview Placeholders" />
          </div>
          <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
            Preview available report templates powered by current database
            metrics. Automated PDF/CSV report generation is scheduled for Phase 2.
          </p>
        </div>
      </div>

      <div className="flex items-start gap-3 rounded-xl border border-[var(--cg-primary)]/30 bg-[var(--cg-surface)] p-3.5 text-xs text-[var(--cg-text-muted)]">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-[var(--cg-primary)]" />
        <div>
          <span className="font-semibold text-[var(--cg-text)]">
            Phase 1 Export Placeholder:
          </span>{" "}
          Download buttons open an export readiness preview. Real report file
          rendering will be implemented alongside the Phase 2 reporting engine.
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {REPORT_TEMPLATES.map((report) => {
          const Icon = report.icon;
          return (
            <Card
              key={report.id}
              className="flex flex-col justify-between hover:border-[var(--cg-primary)]/40 transition-colors"
            >
              <CardHeader>
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] text-[var(--cg-primary)]">
                      <Icon className="h-5 w-5" />
                    </div>
                    <div>
                      <CardTitle>{report.title}</CardTitle>
                      <CardDescription>{report.scope}</CardDescription>
                    </div>
                  </div>
                  <span className="rounded-full border border-[var(--cg-border)] bg-[var(--cg-elevated)] px-2.5 py-0.5 text-[10px] font-semibold text-[var(--cg-text-muted)]">
                    {report.format}
                  </span>
                </div>
              </CardHeader>

              <CardContent className="space-y-4">
                <p className="text-xs leading-relaxed text-[var(--cg-text-muted)]">
                  {report.description}
                </p>

                {summary && (
                  <div className="grid grid-cols-3 gap-2 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-2.5 text-center text-[11px]">
                    <div>
                      <div className="text-[var(--cg-text-muted)]">Resources</div>
                      <div className="font-bold text-[var(--cg-text)]">
                        {summary.total_resources}
                      </div>
                    </div>
                    <div>
                      <div className="text-[var(--cg-text-muted)]">Open Findings</div>
                      <div className="font-bold text-[var(--cg-warning-text)]">
                        {summary.open_findings}
                      </div>
                    </div>
                    <div>
                      <div className="text-[var(--cg-text-muted)]">Posture Score</div>
                      <div className="font-bold text-[var(--cg-primary)]">
                        {summary.security_score}%
                      </div>
                    </div>
                  </div>
                )}

                <div className="flex items-center justify-end gap-2 pt-1">
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => setSelectedReport(report)}
                  >
                    <Download className="h-3.5 w-3.5" />
                    Preview Export (Phase 2)
                  </Button>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <Dialog
        open={Boolean(selectedReport)}
        onOpenChange={(open) => {
          if (!open) setSelectedReport(null);
        }}
      >
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>{selectedReport?.title}</DialogTitle>
            <DialogDescription>
              Export engine placeholder · {selectedReport?.format}
            </DialogDescription>
          </DialogHeader>
          <div className="mt-4 space-y-3 text-xs leading-relaxed text-[var(--cg-text-muted)]">
            <p>
              In Phase 2, CloudGuard will compile live and historical SQLite
              assessment records into downloadable{" "}
              <strong className="text-[var(--cg-text)]">PDF</strong> and{" "}
              <strong className="text-[var(--cg-text)]">CSV</strong> compliance reports.
            </p>
            <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-[11px] font-medium text-[var(--cg-text)]">
              Current DB Snapshot Ready: {summary?.total_resources ?? 14}{" "}
              simulated resources · {summary?.open_findings ?? 11} active findings.
            </div>
          </div>
          <div className="mt-5 flex justify-end">
            <Button onClick={() => setSelectedReport(null)}>Close</Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
