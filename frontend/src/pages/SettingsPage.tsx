import { useCallback, useEffect, useState } from "react";
import {
  Check,
  CloudOff,
  Database,
  Monitor,
  Moon,
  Palette,
  ServerCog,
  Settings,
  Sliders,
  Sun,
} from "lucide-react";
import { Badge, StatusBadge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { type ThemePreference, useTheme } from "@/context/ThemeContext";
import { formatDateTime } from "@/lib/utils";
import { api } from "@/services/api";
import type { SettingsOverview } from "@/types/api";

const THEME_OPTIONS: Array<{
  key: ThemePreference;
  label: string;
  description: string;
  icon: React.ComponentType<{ className?: string }>;
}> = [
  {
    key: "light",
    label: "Light theme",
    description: "Clean cool-slate canvas with high-contrast navy surfaces.",
    icon: Sun,
  },
  {
    key: "dark",
    label: "Dark theme",
    description: "Deep enterprise graphite workspace tuned for low-light SOC review.",
    icon: Moon,
  },
  {
    key: "system",
    label: "System preference",
    description: "Automatically follows your operating system appearance setting.",
    icon: Monitor,
  },
];

export function SettingsPage() {
  const { theme, resolvedTheme, setTheme } = useTheme();
  const [data, setData] = useState<SettingsOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [compactTables, setCompactTables] = useState(false);
  const [showDemoBadges, setShowDemoBadges] = useState(true);

  const loadSettings = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getSettings();
      setData(res);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load system settings."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSettings();
  }, [loadSettings]);

  if (loading) {
    return <LoadingState message="Loading CloudGuard system configuration..." />;
  }

  if (error || !data) {
    return (
      <ErrorState
        message={error ?? "Unable to read settings."}
        onRetry={loadSettings}
      />
    );
  }

  return (
    <div className="space-y-5">
      {/* Explicit Environment & Cloud Connection Status Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <Card className="border-[var(--cg-warning)]/40">
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-xs uppercase tracking-wider text-[var(--cg-text-muted)]">
              <CloudOff className="h-4 w-4 text-[var(--cg-warning-text)]" />
              Cloud Connection
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="font-display text-lg font-bold text-[var(--cg-warning-text)]">
              Cloud connection: Not configured
            </div>
            <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
              No AWS credentials or boto3 clients are connected in Phase 1.
            </p>
          </CardContent>
        </Card>

        <Card className="border-[var(--cg-accent)]/40">
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-xs uppercase tracking-wider text-[var(--cg-text-muted)]">
              <ServerCog className="h-4 w-4 text-[var(--cg-accent)]" />
              Active Environment
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="font-display text-lg font-bold text-[var(--cg-text)]">
              Environment: Local Simulation
            </div>
            <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
              Mode: {data.environment_mode} · {data.phase}
            </p>
          </CardContent>
        </Card>

        <Card className="border-[var(--cg-success)]/35">
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-xs uppercase tracking-wider text-[var(--cg-text-muted)]">
              <Database className="h-4 w-4 text-[var(--cg-success)]" />
              Database Status
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2 font-display text-lg font-bold text-[var(--cg-text)]">
              <span>{data.database_status}</span>
              <StatusBadge status="COMPLETED" />
            </div>
            <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
              {data.database_engine}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Appearance Section */}
      <Card>
        <CardHeader className="sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle className="flex items-center gap-2">
              <Palette className="h-4 w-4 text-[var(--cg-primary)]" />
              Appearance
            </CardTitle>
            <CardDescription>
              Select your preferred interface theme. Synchronised immediately with the header toggle.
            </CardDescription>
          </div>
          <div className="mt-2 inline-flex items-center gap-2 rounded-full border border-[var(--cg-border)] bg-[var(--cg-elevated)] px-3 py-1 text-xs font-medium text-[var(--cg-text)] sm:mt-0">
            <span className="text-[var(--cg-text-muted)]">Current theme:</span>
            <span className="font-semibold capitalize text-[var(--cg-primary)]">
              {theme === "system"
                ? `System (${resolvedTheme})`
                : resolvedTheme}
            </span>
          </div>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            {THEME_OPTIONS.map((opt) => {
              const Icon = opt.icon;
              const isSelected = theme === opt.key;
              return (
                <button
                  key={opt.key}
                  type="button"
                  onClick={() => setTheme(opt.key)}
                  aria-pressed={isSelected}
                  className={`flex flex-col items-start justify-between rounded-xl border p-4 text-left transition-all ${
                    isSelected
                      ? "border-[var(--cg-primary)] bg-[var(--cg-primary)]/10"
                      : "border-[var(--cg-border)] bg-[var(--cg-elevated)]/60 hover:border-[var(--cg-primary)]/40 hover:bg-[var(--cg-elevated)]"
                  }`}
                >
                  <div className="flex w-full items-center justify-between">
                    <div
                      className={`flex h-9 w-9 items-center justify-center rounded-lg border ${
                        isSelected
                          ? "border-[var(--cg-primary)]/40 bg-[var(--cg-primary)] text-[#FFFFFF]"
                          : "border-[var(--cg-border)] bg-[var(--cg-surface)] text-[var(--cg-text-muted)]"
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                    </div>
                    {isSelected && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-[var(--cg-primary)]/15 px-2 py-0.5 text-[10px] font-semibold text-[var(--cg-primary)]">
                        <Check className="h-3 w-3" />
                        Selected
                      </span>
                    )}
                  </div>
                  <div className="mt-3">
                    <div className="font-display text-sm font-bold text-[var(--cg-text)]">
                      {opt.label}
                    </div>
                    <p className="mt-1 text-xs leading-relaxed text-[var(--cg-text-muted)]">
                      {opt.description}
                    </p>
                  </div>
                </button>
              );
            })}
          </div>
        </CardContent>
      </Card>

      {/* General & Preferences */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Settings className="h-4 w-4 text-[var(--cg-primary)]" />
              General &amp; Environment Configuration
            </CardTitle>
            <CardDescription>
              Read-only Phase 1 settings persisted in application_settings
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="divide-y divide-[var(--cg-border)] text-xs">
              {data.settings.map((setting) => (
                <div
                  key={setting.id}
                  className="flex items-center justify-between gap-4 py-2.5"
                >
                  <div>
                    <div className="font-mono font-semibold text-[var(--cg-text)]">
                      {setting.setting_key}
                    </div>
                    <div className="text-[10px] text-[var(--cg-text-muted)]">
                      Updated {formatDateTime(setting.updated_at)}
                    </div>
                  </div>
                  <Badge variant="muted">{setting.setting_value}</Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <div className="space-y-4">
          {/* Application Preferences */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Sliders className="h-4 w-4 text-[var(--cg-primary)]" />
                Application Preferences (Local UI)
              </CardTitle>
              <CardDescription>
                Workspace display preferences stored locally in browser session
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              <label className="flex cursor-pointer items-center justify-between rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3">
                <div>
                  <div className="font-semibold text-[var(--cg-text)]">
                    Display Simulation Context Badges
                  </div>
                  <div className="text-[11px] text-[var(--cg-text-muted)]">
                    Clearly mark all seeded datasets across pages
                  </div>
                </div>
                <input
                  type="checkbox"
                  checked={showDemoBadges}
                  onChange={(e) => setShowDemoBadges(e.target.checked)}
                  className="h-4 w-4 accent-[var(--cg-primary)]"
                />
              </label>

              <label className="flex cursor-pointer items-center justify-between rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3">
                <div>
                  <div className="font-semibold text-[var(--cg-text)]">
                    Compact Table Density
                  </div>
                  <div className="text-[11px] text-[var(--cg-text-muted)]">
                    Prefer denser row spacing on wide monitors
                  </div>
                </div>
                <input
                  type="checkbox"
                  checked={compactTables}
                  onChange={(e) => setCompactTables(e.target.checked)}
                  className="h-4 w-4 accent-[var(--cg-primary)]"
                />
              </label>
            </CardContent>
          </Card>

          {/* Future AWS Integration Placeholder */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <CloudOff className="h-4 w-4 text-[var(--cg-warning-text)]" />
                Future AWS Integration (Phase 2)
              </CardTitle>
              <CardDescription>
                Registered cloud accounts in SQLite · Credentials are never
                stored in SQLite
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              {data.cloud_accounts.map((acc) => (
                <div
                  key={acc.id}
                  className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-[var(--cg-text)]">
                      {acc.account_name}
                    </span>
                    <Badge variant="warning">
                      {acc.connection_status.replace(/_/g, " ")}
                    </Badge>
                  </div>
                  <div className="mt-1 text-[11px] text-[var(--cg-text-muted)]">
                    Provider: {acc.provider} · ID: {acc.account_identifier} ·
                    Region: {acc.region}
                  </div>
                </div>
              ))}
              <p className="text-[11px] leading-relaxed text-[var(--cg-text-muted)]">
                Phase 2 will introduce read-only IAM role / STS integration for
                AWS S3, IAM, and EC2 Security Group posture assessment without
                altering the Phase 1 UI architecture.
              </p>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
