import * as React from "react";
import { cn } from "@/lib/utils";

type BadgeVariant =
  | "default"
  | "critical"
  | "high"
  | "medium"
  | "low"
  | "secure"
  | "info"
  | "warning"
  | "muted";

const VARIANT_CLASSES: Record<BadgeVariant, string> = {
  default: "bg-[var(--cg-primary)]/12 text-[var(--cg-primary)] border-[var(--cg-primary)]/30",
  critical: "bg-[var(--cg-critical)]/12 text-[var(--cg-critical-text)] border-[var(--cg-critical)]/35",
  high: "bg-[var(--cg-warning)]/15 text-[var(--cg-warning-text)] border-[var(--cg-warning)]/40",
  medium: "bg-[var(--cg-warning)]/12 text-[var(--cg-warning-text)] border-[var(--cg-warning)]/35",
  low: "bg-[var(--cg-accent)]/12 text-[var(--cg-accent-text)] border-[var(--cg-accent)]/35",
  secure: "bg-[var(--cg-success)]/12 text-[var(--cg-success)] border-[var(--cg-success)]/35",
  info: "bg-[var(--cg-accent)]/12 text-[var(--cg-accent-text)] border-[var(--cg-accent)]/35",
  warning: "bg-[var(--cg-warning)]/15 text-[var(--cg-warning-text)] border-[var(--cg-warning)]/40",
  muted: "bg-[var(--cg-elevated)] text-[var(--cg-text-muted)] border-[var(--cg-border)]",
};

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant;
}

export function Badge({
  className,
  variant = "default",
  children,
  ...props
}: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide",
        VARIANT_CLASSES[variant],
        className
      )}
      {...props}
    >
      {children}
    </span>
  );
}

export function SeverityBadge({ severity }: { severity: string }) {
  const upper = severity.toUpperCase();
  const variant: BadgeVariant =
    upper === "CRITICAL"
      ? "critical"
      : upper === "HIGH"
        ? "high"
        : upper === "MEDIUM"
          ? "medium"
          : "low";
  return <Badge variant={variant}>{upper}</Badge>;
}

export function PriorityBadge({ priority }: { priority?: string | null }) {
  const upper = (priority ?? "P3").toUpperCase();
  const variant: BadgeVariant =
    upper === "P1"
      ? "critical"
      : upper === "P2"
        ? "high"
        : upper === "P3"
          ? "medium"
          : "low";
  return <Badge variant={variant}>{upper}</Badge>;
}

export function ResourceRiskBadge({
  score,
  grade,
}: {
  score?: number;
  grade?: string;
}) {
  const safeScore = typeof score === "number" ? score : 0;
  const g = (grade ?? (safeScore >= 75 ? "CRITICAL" : safeScore >= 45 ? "HIGH" : safeScore >= 20 ? "MEDIUM" : "LOW")).toUpperCase();
  const variant: BadgeVariant =
    g === "CRITICAL"
      ? "critical"
      : g === "HIGH"
        ? "high"
        : g === "MEDIUM"
          ? "medium"
          : safeScore === 0
            ? "secure"
            : "low";
  return (
    <Badge variant={variant} className="font-mono">
      {safeScore.toFixed(1)} / 100 · {g}
    </Badge>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const upper = status.toUpperCase();
  let variant: BadgeVariant = "muted";
  if (
    upper === "SECURE" ||
    upper === "COMPLETED" ||
    upper === "RESOLVED" ||
    upper === "APPROVED" ||
    upper === "SUCCESS" ||
    upper === "COMPLIANT" ||
    upper === "PASS"
  ) {
    variant = "secure";
  } else if (
    upper === "MISCONFIGURED" ||
    upper === "FAILED" ||
    upper === "DENIED" ||
    upper === "REJECTED" ||
    upper === "NON_COMPLIANT" ||
    upper === "FAIL"
  ) {
    variant = "critical";
  } else if (upper === "OPEN" || upper === "PENDING" || upper === "NOT_ASSESSED" || upper === "UNKNOWN") {
    variant = "warning";
  } else if (upper === "IN_PROGRESS" || upper === "RUNNING") {
    variant = "info";
  }
  return <Badge variant={variant}>{upper.replace(/_/g, " ")}</Badge>;
}
