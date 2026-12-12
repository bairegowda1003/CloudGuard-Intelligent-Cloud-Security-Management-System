import { useCallback, useEffect, useState } from "react";
import { RefreshCw, ShieldCheck } from "lucide-react";
import { useOutletContext } from "react-router-dom";
import { DashboardCharts } from "@/components/dashboard/DashboardCharts";
import { RecentFindingsAndActivity } from "@/components/dashboard/RecentFindingsAndActivity";
import { SummaryCards } from "@/components/dashboard/SummaryCards";
import { FindingDetailDialog } from "@/components/findings/FindingDetailDialog";
import { Button } from "@/components/ui/button";
import {
  ErrorState,
  LoadingState,
  SimulatedDataNotice,
} from "@/components/ui/states";
import { formatDateTime } from "@/lib/utils";
import { api } from "@/services/api";
import type {
  DashboardAnalytics,
  DashboardSummary,
  DemoUser,
  SecurityFindingDetail,
} from "@/types/api";

export function DashboardPage() {
  const outletContext = useOutletContext<{ user?: DemoUser } | null>();
  const userName = outletContext?.user?.full_name ?? "Security Administrator";

  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [analytics, setAnalytics] = useState<DashboardAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [detailOpen, setDetailOpen] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [selectedFinding, setSelectedFinding] =
    useState<SecurityFindingDetail | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [summaryData, analyticsData] = await Promise.all([
        api.getDashboardSummary(),
        api.getDashboardAnalytics(),
      ]);
      setSummary(summaryData);
      setAnalytics(analyticsData);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load dashboard metrics."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const handleSelectFinding = async (findingId: number) => {
    setDetailOpen(true);
    setDetailLoading(true);
    setSelectedFinding(null);
    try {
      const detail = await api.getFindingDetail(findingId);
      setSelectedFinding(detail);
    } catch {
      setDetailOpen(false);
    } finally {
      setDetailLoading(false);
    }
  };

  if (loading) {
    return <LoadingState message="Loading CloudGuard posture overview..." />;
  }

  if (error || !summary || !analytics) {
    return (
      <ErrorState
        message={error ?? "Dashboard data is unavailable."}
        onRetry={loadDashboard}
      />
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Welcome & Environment Bar */}
      <div className="cg-card flex flex-col gap-3 rounded-xl px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="font-display text-base font-bold text-[var(--cg-text)]">
              Welcome back, {userName}
            </h2>
            <SimulatedDataNotice label="Local Simulation" />
          </div>
          <p className="mt-1 flex items-center gap-2 text-xs text-[var(--cg-text-muted)]">
            <ShieldCheck className="h-3.5 w-3.5 text-[var(--cg-success)]" />
            <span>
              Cloud connection:{" "}
              <strong className="font-semibold text-[var(--cg-text)]">
                {summary.cloud_connection_status.replace(/_/g, " ")}
              </strong>
            </span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs text-[var(--cg-text-muted)]">
          <span>
            Last seeded snapshot: {formatDateTime(summary.last_scan_at)}
          </span>
          <Button variant="secondary" size="sm" onClick={loadDashboard}>
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </Button>
        </div>
      </div>

      {/* 4 Primary KPI Indicators */}
      <SummaryCards summary={summary} />

      {/* Main Analytics Charts */}
      <DashboardCharts analytics={analytics} />

      {/* Recent Findings Table (Clickable) + Recent Activity */}
      <RecentFindingsAndActivity
        recentFindings={analytics.recent_findings}
        recentActivity={analytics.recent_activity}
        onSelectFinding={handleSelectFinding}
      />

      <FindingDetailDialog
        finding={selectedFinding}
        loading={detailLoading}
        open={detailOpen}
        onOpenChange={setDetailOpen}
      />
    </div>
  );
}
