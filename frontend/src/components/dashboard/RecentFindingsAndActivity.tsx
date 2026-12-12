import { ArrowRight, History, PlusCircle, ShieldAlert, UserCog } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, PriorityBadge, SeverityBadge, StatusBadge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { formatDateTime, RESOURCE_TYPE_LABELS } from "@/lib/utils";
import type { RecentActivityItem, RecentFindingItem } from "@/types/api";

function ActivityIcon({ type }: { type: string }) {
  if (type === "SCAN_RECORD") {
    return <History className="h-4 w-4 text-[var(--cg-accent)]" />;
  }
  if (type === "RESOURCE_ADDED") {
    return <PlusCircle className="h-4 w-4 text-[var(--cg-success)]" />;
  }
  if (type === "FINDING_RECORDED") {
    return <ShieldAlert className="h-4 w-4 text-[var(--cg-critical)]" />;
  }
  return <UserCog className="h-4 w-4 text-[var(--cg-primary)]" />;
}

export function RecentFindingsAndActivity({
  recentFindings,
  recentActivity,
  onSelectFinding,
}: {
  recentFindings: RecentFindingItem[];
  recentActivity: RecentActivityItem[];
  onSelectFinding?: (findingId: number) => void;
}) {
  return (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
      {/* Recent Security Findings Table */}
      <Card className="xl:col-span-7">
        <CardHeader className="flex flex-row items-center justify-between space-y-0">
          <div>
            <CardTitle>Recent Security Findings</CardTitle>
            <CardDescription>
              Click any finding row to inspect evidence and recommendations
            </CardDescription>
          </div>
          <Link
            to="/findings"
            className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--cg-primary)] hover:underline"
          >
            View all
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[var(--cg-border)] text-[11px] uppercase tracking-wider text-[var(--cg-text-muted)]">
                  <th className="pb-2.5 pr-3 font-semibold">Finding</th>
                  <th className="pb-2.5 pr-3 font-semibold">Resource</th>
                  <th className="pb-2.5 pr-3 font-semibold">Priority</th>
                  <th className="pb-2.5 pr-3 font-semibold">Severity</th>
                  <th className="pb-2.5 pr-3 font-semibold">Status</th>
                  <th className="pb-2.5 font-semibold text-right">Score (/10)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--cg-border)]">
                {recentFindings.map((f) => (
                  <tr
                    key={f.id}
                    onClick={() => onSelectFinding?.(f.id)}
                    className={
                      onSelectFinding
                        ? "cursor-pointer hover:bg-[var(--cg-elevated)] transition-colors"
                        : "hover:bg-[var(--cg-elevated)] transition-colors"
                    }
                  >
                    <td className="py-3 pr-3">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="font-mono text-[11px] font-semibold text-[var(--cg-primary)]">
                          {f.finding_code}
                        </span>
                        <Badge variant={f.source === "ENGINE" ? "info" : "muted"} className="px-1.5 py-0 text-[9px]">
                          {f.source ?? "SEEDED"}
                        </Badge>
                        {f.rule_id && (
                          <span className="font-mono text-[10px] text-[var(--cg-text-muted)]">
                            {f.rule_id}
                          </span>
                        )}
                      </div>
                      <div className="mt-0.5 font-medium text-[var(--cg-text)]">
                        {f.title}
                      </div>
                    </td>
                    <td className="py-3 pr-3">
                      <div className="font-medium text-[var(--cg-text)]">
                        {f.resource_name}
                      </div>
                      <div className="text-[11px] text-[var(--cg-text-muted)]">
                        {RESOURCE_TYPE_LABELS[f.resource_type] ?? f.resource_type}
                      </div>
                    </td>
                    <td className="py-3 pr-3">
                      <PriorityBadge priority={f.priority} />
                    </td>
                    <td className="py-3 pr-3">
                      <SeverityBadge severity={f.severity} />
                    </td>
                    <td className="py-3 pr-3">
                      <StatusBadge status={f.status} />
                    </td>
                    <td className="py-3 text-right font-mono font-bold text-[var(--cg-text)]">
                      {f.risk_score.toFixed(1)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* Recent Activity Feed */}
      <Card className="xl:col-span-5">
        <CardHeader className="flex flex-row items-center justify-between space-y-0">
          <div>
            <CardTitle>Recent Activity</CardTitle>
            <CardDescription>
              Resources, findings, scan snapshots, and admin actions
            </CardDescription>
          </div>
          <Link
            to="/audit-logs"
            className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--cg-primary)] hover:underline"
          >
            Audit logs
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {recentActivity.map((item) => (
              <div
                key={item.id}
                className="flex items-start gap-3 rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)]/70 p-3 hover:bg-[var(--cg-elevated)] transition-colors"
              >
                <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)]">
                  <ActivityIcon type={item.activity_type} />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate text-xs font-semibold text-[var(--cg-text)]">
                      {item.title}
                    </span>
                    <StatusBadge status={item.status} />
                  </div>
                  <p className="mt-0.5 text-[11px] leading-relaxed text-[var(--cg-text-muted)]">
                    {item.description}
                  </p>
                  <div className="mt-1.5 flex items-center justify-between text-[10px] text-[var(--cg-text-muted)]">
                    <span>{item.actor}</span>
                    <span>{formatDateTime(item.timestamp)}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
