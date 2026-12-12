import { AlertTriangle, Database, Inbox, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { usePreferences } from "@/context/PreferencesContext";

export function SimulatedDataNotice({
  label = "Local Simulation Data",
  alwaysShow = false,
}: {
  label?: string;
  alwaysShow?: boolean;
}) {
  const { preferences } = usePreferences();
  if (!alwaysShow && !preferences.display_simulation_badges) {
    return null;
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--cg-accent)]/35 bg-[var(--cg-accent)]/12 px-2.5 py-0.5 text-[11px] font-semibold text-[var(--cg-accent-text)]">
      <span className="h-1.5 w-1.5 rounded-full bg-[var(--cg-accent)]" />
      {label}
    </span>
  );
}

export function LoadingState({ message = "Loading CloudGuard workspace data..." }: { message?: string }) {
  return (
    <div className="space-y-4 py-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div
            key={i}
            className="h-28 animate-pulse rounded-xl border border-[var(--cg-border)] bg-[var(--cg-surface)]"
          />
        ))}
      </div>
      <Card className="flex items-center justify-center gap-3 p-10 text-sm text-[var(--cg-text-muted)]">
        <RefreshCw className="h-4 w-4 animate-spin text-[var(--cg-primary)]" />
        <span>{message}</span>
      </Card>
    </div>
  );
}

export function TableLoadingState({ rows = 5 }: { rows?: number }) {
  return (
    <div className="space-y-2.5 p-4">
      {Array.from({ length: rows }).map((_, idx) => (
        <div
          key={idx}
          className="h-11 w-full animate-pulse rounded-lg bg-[var(--cg-elevated)]"
        />
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  actionLabel,
  onAction,
}: {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-[var(--cg-border)] bg-[var(--cg-elevated)] px-6 py-12 text-center">
      <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-xl border border-[var(--cg-border)] bg-[var(--cg-surface)] text-[var(--cg-primary)]">
        <Inbox className="h-5 w-5" />
      </div>
      <h4 className="font-display text-sm font-bold text-[var(--cg-text)]">{title}</h4>
      <p className="mt-1 max-w-md text-xs text-[var(--cg-text-muted)]">{description}</p>
      {actionLabel && onAction && (
        <Button variant="secondary" size="sm" className="mt-4" onClick={onAction}>
          {actionLabel}
        </Button>
      )}
    </div>
  );
}

export function ErrorState({
  title = "Unable to load data from backend API",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <Card className="border-[var(--cg-critical)]/40 bg-[var(--cg-critical)]/8 p-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[var(--cg-critical)]/15 text-[var(--cg-critical)]">
            <AlertTriangle className="h-5 w-5" />
          </div>
          <div>
            <h4 className="font-display text-sm font-bold text-[var(--cg-text)]">{title}</h4>
            <p className="mt-0.5 text-xs text-[var(--cg-text-muted)]">{message}</p>
            <p className="mt-1 flex items-center gap-1.5 text-[11px] text-[var(--cg-text-muted)]">
              <Database className="h-3 w-3 text-[var(--cg-primary)]" />
              Ensure the FastAPI server is running on port 8000 with seeded SQLite data.
            </p>
          </div>
        </div>
        {onRetry && (
          <Button variant="secondary" size="sm" onClick={onRetry}>
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </Button>
        )}
      </div>
    </Card>
  );
}
