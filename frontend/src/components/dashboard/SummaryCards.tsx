import { motion, useReducedMotion } from "motion/react";
import {
  AlertOctagon,
  Gauge,
  Server,
  ShieldAlert,
} from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import type { DashboardSummary } from "@/types/api";

/**
 * Four enterprise KPI indicators consistent with backend summary & severity chart:
 * 1. Total Cloud Resources
 * 2. Security Findings (open/active findings)
 * 3. Critical Risks
 * 4. Security Posture Score
 */
export function SummaryCards({ summary }: { summary: DashboardSummary }) {
  const prefersReducedMotion = useReducedMotion();

  const sourceLabel =
    summary.scoring_source === "ENGINE"
      ? "Engine Assessment Posture (0–100%)"
      : "Seeded Posture Benchmark (0–100%)";

  const pri = summary.priority_distribution;
  const priLine = pri
    ? `P1: ${pri.P1 ?? 0} · P2: ${pri.P2 ?? 0} · P3: ${pri.P3 ?? 0} · P4: ${pri.P4 ?? 0}`
    : `${summary.critical_findings} critical · ${summary.high_findings} high · ${summary.medium_findings} med · ${summary.low_findings} low`;

  const cards = [
    {
      title: "Total Cloud Resources",
      value: summary.total_resources,
      subtitle: `${summary.secure_resources} compliant · ${summary.misconfigured_resources} misconfigured`,
      icon: Server,
      iconStyle: "text-[var(--cg-primary)] bg-[var(--cg-primary)]/12",
    },
    {
      title: `Security Findings (${summary.scoring_source ?? "SEEDED"})`,
      value: summary.open_findings,
      subtitle: priLine,
      icon: ShieldAlert,
      iconStyle: "text-[var(--cg-warning)] bg-[var(--cg-warning)]/15",
    },
    {
      title: "Critical / P1 Risks",
      value: `${summary.critical_findings}${pri ? ` / P1:${pri.P1 ?? 0}` : ""}`,
      subtitle: `${summary.high_findings} high · Immediate triage priority (simulated)`,
      icon: AlertOctagon,
      iconStyle: "text-[var(--cg-critical)] bg-[var(--cg-critical)]/12",
    },
    {
      title: "Security Posture (0–100%)",
      value: `${summary.security_score.toFixed(1)}%`,
      subtitle: sourceLabel,
      icon: Gauge,
      iconStyle: "text-[var(--cg-success)] bg-[var(--cg-success)]/12",
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {cards.map((item, idx) => {
        const Icon = item.icon;
        return (
          <motion.div
            key={item.title}
            initial={prefersReducedMotion ? false : { y: 8 }}
            animate={{ y: 0 }}
            transition={{ duration: 0.25, delay: idx * 0.04 }}
          >
            <Card className="h-full hover:border-[var(--cg-primary)]/40 transition-colors">
              <CardContent className="p-5">
                <div className="flex items-start justify-between gap-2">
                  <span className="text-xs font-semibold text-[var(--cg-text-muted)]">
                    {item.title}
                  </span>
                  <div
                    className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${item.iconStyle}`}
                  >
                    <Icon className="h-4 w-4" />
                  </div>
                </div>
                <div className="mt-3 font-display text-3xl font-bold tracking-tight text-[var(--cg-text)]">
                  {item.value}
                </div>
                <div className="mt-1.5 text-[11px] text-[var(--cg-text-muted)]">
                  {item.subtitle}
                </div>
              </CardContent>
            </Card>
          </motion.div>
        );
      })}
    </div>
  );
}
