import { useCallback, useEffect, useState } from "react";
import { Cpu, Play, RefreshCw, ShieldCheck } from "lucide-react";
import { useOutletContext } from "react-router-dom";
import { DashboardCharts } from "@/components/dashboard/DashboardCharts";
import { RecentFindingsAndActivity } from "@/components/dashboard/RecentFindingsAndActivity";
import { SummaryCards } from "@/components/dashboard/SummaryCards";
import { FindingDetailDialog } from "@/components/findings/FindingDetailDialog";
import { Badge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  ErrorState,
  LoadingState,
  SimulatedDataNotice,
} from "@/components/ui/states";
import { formatDateTime } from "@/lib/utils";
import { api } from "@/services/api";
import type {
  AssessmentSummary,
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
  const [assessmentSummary, setAssessmentSummary] =
    useState<AssessmentSummary | null>(null);
  const [runningAssessment, setRunningAssessment] = useState(false);
  const [assessmentNotice, setAssessmentNotice] = useState<string | null>(null);
  const [assessmentError, setAssessmentError] = useState<string | null>(null);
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
      const [summaryData, analyticsData, assessData] = await Promise.all([
        api.getDashboardSummary(),
        api.getDashboardAnalytics(),
        api.getAssessmentSummary(),
      ]);
      setSummary(summaryData);
      setAnalytics(analyticsData);
      setAssessmentSummary(assessData);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load dashboard metrics."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  const handleRunAssessment = async () => {
    setRunningAssessment(true);
    setAssessmentNotice(null);
    setAssessmentError(null);
    try {
      const res = await api.runAssessment();
      setAssessmentNotice(
        `Assessment ${res.scan_name} completed: ${res.total_resources} resources, ${res.total_rules_evaluated} rule checks, ${res.total_findings} findings detected (${res.new_findings_count} new, ${res.updated_findings_count} updated, ${res.resolved_findings_count} resolved).`
      );
      await loadDashboard();
    } catch (err) {
      setAssessmentError(
        err instanceof Error ? err.message : "Simulated assessment execution failed."
      );
    } finally {
      setRunningAssessment(false);
    }
  };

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

      {/* Rule-Based Assessment Engine Overview (separated from Seeded Baseline) */}
      {assessmentSummary && (
        <Card>
          <CardContent className="p-4 sm:p-5">
            <div className="flex flex-col gap-3 border-b border-[var(--cg-border)] pb-3.5 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <Cpu className="h-4 w-4 text-[var(--cg-primary)]" />
                  <h3 className="font-display text-sm font-bold text-[var(--cg-text)]">
                    Simulated Security Assessment Engine
                  </h3>
                  {assessmentSummary.latest_status ? (
                    <StatusBadge status={assessmentSummary.latest_status} />
                  ) : (
                    <Badge variant="muted">NOT RUN YET</Badge>
                  )}
                  <Badge variant="info">
                    {assessmentSummary.environment_notice}
                  </Badge>
                </div>
                <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
                  {assessmentSummary.has_assessment
                    ? `Latest run ${assessmentSummary.latest_scan_name} completed ${formatDateTime(assessmentSummary.last_assessed_at)} · Distinct from ${assessmentSummary.seeded_findings_total} baseline seeded demo findings.`
                    : `Ready with ${assessmentSummary.rules_registered} detection rules. Currently displaying ${assessmentSummary.seeded_findings_total} baseline seeded demonstration findings.`}
                </p>
              </div>

              <Button
                size="sm"
                disabled={runningAssessment}
                onClick={handleRunAssessment}
              >
                <Play className="h-3.5 w-3.5" />
                {runningAssessment ? "Assessing..." : "Run Assessment"}
              </Button>
            </div>

            {assessmentNotice && (
              <div className="mt-3 rounded-lg border border-[var(--cg-success)]/40 bg-[var(--cg-success)]/10 px-3 py-2 text-xs font-medium text-[var(--cg-success)]">
                {assessmentNotice}
              </div>
            )}
            {assessmentError && (
              <div
                role="alert"
                className="mt-3 rounded-lg border border-[var(--cg-critical)]/40 bg-[var(--cg-critical)]/10 px-3 py-2 text-xs font-medium text-[var(--cg-critical)]"
              >
                {assessmentError}
              </div>
            )}

            <div className="mt-3.5 grid grid-cols-2 gap-3 text-xs sm:grid-cols-3 lg:grid-cols-6">
              <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-2.5">
                <div className="text-[11px] text-[var(--cg-text-muted)]">Resources Evaluated</div>
                <div className="mt-0.5 font-display text-base font-bold text-[var(--cg-text)]">
                  {assessmentSummary.resources_evaluated}
                </div>
              </div>
              <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-2.5">
                <div className="text-[11px] text-[var(--cg-text-muted)]">Rules Evaluated</div>
                <div className="mt-0.5 font-display text-base font-bold text-[var(--cg-text)]">
                  {assessmentSummary.rules_evaluated}
                </div>
              </div>
              <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-2.5">
                <div className="text-[11px] text-[var(--cg-text-muted)]">New Findings</div>
                <div className="mt-0.5 font-display text-base font-bold text-[var(--cg-primary)]">
                  {assessmentSummary.new_findings_count}
                </div>
              </div>
              <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-2.5">
                <div className="text-[11px] text-[var(--cg-text-muted)]">Active Engine Risks</div>
                <div className="mt-0.5 font-display text-base font-bold text-[var(--cg-text)]">
                  {assessmentSummary.engine_open_findings}
                </div>
              </div>
              <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-2.5">
                <div className="text-[11px] text-[var(--cg-text-muted)]">
                  Priority (P1–P4)
                </div>
                <div className="mt-0.5 font-mono text-xs font-bold text-[var(--cg-text)]">
                  {assessmentSummary.priority_distribution
                    ? `${assessmentSummary.priority_distribution.P1 ?? 0}/${assessmentSummary.priority_distribution.P2 ?? 0}/${assessmentSummary.priority_distribution.P3 ?? 0}/${assessmentSummary.priority_distribution.P4 ?? 0}`
                    : `${assessmentSummary.severity_distribution.CRITICAL}/${assessmentSummary.severity_distribution.HIGH}/${assessmentSummary.severity_distribution.MEDIUM}/${assessmentSummary.severity_distribution.LOW}`}
                </div>
              </div>
              <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-2.5">
                <div className="text-[11px] text-[var(--cg-text-muted)]">Engine Posture (0–100%)</div>
                <div className="mt-0.5 font-display text-base font-bold text-[var(--cg-success)]">
                  {assessmentSummary.engine_posture_score !== null
                    ? `${assessmentSummary.engine_posture_score.toFixed(1)}%`
                    : "Not Assessed"}
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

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
        onFindingUpdated={(updated) => setSelectedFinding(updated)}
      />
    </div>
  );
}
