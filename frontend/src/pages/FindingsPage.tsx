import { useCallback, useEffect, useState } from "react";
import { Eye, Search, ShieldAlert } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { FindingDetailDialog } from "@/components/findings/FindingDetailDialog";
import { Badge, PriorityBadge, SeverityBadge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { TablePagination } from "@/components/ui/pagination";
import {
  EmptyState,
  ErrorState,
  SimulatedDataNotice,
  TableLoadingState,
} from "@/components/ui/states";
import { formatShortDate, RESOURCE_TYPE_LABELS } from "@/lib/utils";
import { api } from "@/services/api";
import type {
  RuleCatalogueItem,
  SecurityFinding,
  SecurityFindingDetail,
} from "@/types/api";

export function FindingsPage() {
  const [searchParams] = useSearchParams();
  const [findings, setFindings] = useState<SecurityFinding[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState(searchParams.get("search") ?? "");
  const [severity, setSeverity] = useState("ALL");
  const [priorityFilter, setPriorityFilter] = useState("ALL");
  const [category, setCategory] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [resourceType, setResourceType] = useState("ALL");
  const [sourceFilter, setSourceFilter] = useState("ALL");
  const [ruleIdFilter, setRuleIdFilter] = useState("ALL");
  const [rules, setRules] = useState<RuleCatalogueItem[]>([]);

  const [detailOpen, setDetailOpen] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [selectedFinding, setSelectedFinding] =
    useState<SecurityFindingDetail | null>(null);

  useEffect(() => {
    const q = searchParams.get("search");
    if (q !== null) {
      setSearch(q);
      setPage(1);
    }
  }, [searchParams]);

  useEffect(() => {
    void api
      .getAssessmentRules()
      .then((res) => setRules(res.rules))
      .catch(() => null);
  }, []);

  const fetchFindings = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getFindings({
        search: search || undefined,
        severity,
        priority: priorityFilter,
        category,
        status: statusFilter,
        resource_type: resourceType,
        source: sourceFilter,
        rule_id: ruleIdFilter,
        sort_by: "priority",
        page,
        page_size: pageSize,
      });
      setFindings(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to fetch security findings."
      );
    } finally {
      setLoading(false);
    }
  }, [
    search,
    severity,
    priorityFilter,
    category,
    statusFilter,
    resourceType,
    sourceFilter,
    ruleIdFilter,
    page,
    pageSize,
  ]);

  useEffect(() => {
    void fetchFindings();
  }, [fetchFindings]);

  const openDetail = async (findingId: number) => {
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

  return (
    <div className="space-y-5">
      <div className="cg-card flex flex-col gap-3 rounded-xl p-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="font-display text-base font-bold text-[var(--cg-text)]">
              Security Findings Management
            </h2>
            <SimulatedDataNotice label="LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION" />
          </div>
          <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
            Prioritized P1–P4 findings scored on a contextual 0–10 Finding Risk
            Score scale across ENGINE rules and SEEDED demonstration records.
          </p>
        </div>
      </div>

      <Card>
        <CardHeader className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <CardTitle className="flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-[var(--cg-primary)]" />
              Findings Queue ({total})
            </CardTitle>
          </div>

          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-8">
            <div className="relative sm:col-span-2 lg:col-span-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--cg-text-muted)]" />
              <Input
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
                placeholder="Search ID, rule, resource..."
                className="pl-8 text-xs"
              />
            </div>

            <Select
              value={sourceFilter}
              onChange={(e) => {
                setSourceFilter(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by finding source"
              className="text-xs"
            >
              <option value="ALL">All Sources</option>
              <option value="ENGINE">Engine Rules</option>
              <option value="SEEDED">Seeded Demo</option>
            </Select>

            <Select
              value={ruleIdFilter}
              onChange={(e) => {
                setRuleIdFilter(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by rule ID"
              className="text-xs"
            >
              <option value="ALL">All Rule IDs</option>
              {rules.map((r) => (
                <option key={r.rule_id} value={r.rule_id}>
                  {r.rule_id}
                </option>
              ))}
            </Select>

            <Select
              value={priorityFilter}
              onChange={(e) => {
                setPriorityFilter(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by priority"
              className="text-xs"
            >
              <option value="ALL">All Priorities</option>
              <option value="P1">P1 – Critical</option>
              <option value="P2">P2 – High</option>
              <option value="P3">P3 – Medium</option>
              <option value="P4">P4 – Low</option>
            </Select>

            <Select
              value={severity}
              onChange={(e) => {
                setSeverity(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by severity"
              className="text-xs"
            >
              <option value="ALL">All Severities</option>
              <option value="CRITICAL">Critical</option>
              <option value="HIGH">High</option>
              <option value="MEDIUM">Medium</option>
              <option value="LOW">Low</option>
            </Select>

            <Select
              value={category}
              onChange={(e) => {
                setCategory(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by category"
              className="text-xs"
            >
              <option value="ALL">All Categories</option>
              <option value="Storage Security">Storage Security</option>
              <option value="Identity & Access">Identity &amp; Access</option>
              <option value="Network Security">Network Security</option>
              <option value="Data Protection">Data Protection</option>
              <option value="Logging & Monitoring">Logging &amp; Monitoring</option>
              <option value="Compute Hardening">Compute Hardening</option>
            </Select>

            <Select
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by status"
              className="text-xs"
            >
              <option value="ALL">All Statuses</option>
              <option value="OPEN">Open</option>
              <option value="IN_PROGRESS">In Progress</option>
              <option value="RESOLVED">Resolved</option>
              <option value="ACCEPTED_RISK">Accepted Risk</option>
            </Select>

            <Select
              value={resourceType}
              onChange={(e) => {
                setResourceType(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by resource type"
              className="text-xs"
            >
              <option value="ALL">All Resource Types</option>
              <option value="S3_BUCKET">S3 Bucket</option>
              <option value="IAM_USER">IAM User</option>
              <option value="IAM_POLICY">IAM Policy</option>
              <option value="EC2_INSTANCE">EC2 Instance</option>
              <option value="SECURITY_GROUP">Security Group</option>
            </Select>
          </div>
        </CardHeader>

        <CardContent>
          {error ? (
            <ErrorState message={error} onRetry={fetchFindings} />
          ) : loading ? (
            <TableLoadingState rows={6} />
          ) : findings.length === 0 ? (
            <EmptyState
              title="No findings match your filters"
              description="Reset one or more filters (or run the assessment engine in Scan History to generate ENGINE detections)."
              actionLabel="Reset Filters"
              onAction={() => {
                setSearch("");
                setSeverity("ALL");
                setPriorityFilter("ALL");
                setCategory("ALL");
                setStatusFilter("ALL");
                setResourceType("ALL");
                setSourceFilter("ALL");
                setRuleIdFilter("ALL");
                setPage(1);
              }}
            />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[var(--cg-border)] text-[11px] uppercase tracking-wider text-[var(--cg-text-muted)]">
                      <th className="pb-3 pr-3 font-semibold">Finding / Rule</th>
                      <th className="pb-3 pr-3 font-semibold">Title &amp; Recommendation</th>
                      <th className="pb-3 pr-3 font-semibold">Resource</th>
                      <th className="pb-3 pr-3 font-semibold">Source</th>
                      <th className="pb-3 pr-3 font-semibold">Priority</th>
                      <th className="pb-3 pr-3 font-semibold">Severity</th>
                      <th className="pb-3 pr-3 font-semibold">Risk (/10)</th>
                      <th className="pb-3 pr-3 font-semibold">Status</th>
                      <th className="pb-3 pr-3 font-semibold">Detected</th>
                      <th className="pb-3 text-right font-semibold">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--cg-border)]">
                    {findings.map((f) => (
                      <tr
                        key={f.id}
                        className="hover:bg-[var(--cg-elevated)] transition-colors"
                      >
                        <td className="py-3.5 pr-3">
                          <div className="font-mono font-bold text-[var(--cg-primary)]">
                            {f.finding_code}
                          </div>
                          {f.rule_id && (
                            <div className="mt-0.5 font-mono text-[10px] font-semibold text-[var(--cg-text-muted)]">
                              Rule: {f.rule_id}
                            </div>
                          )}
                        </td>
                        <td className="max-w-[280px] py-3.5 pr-3">
                          <div className="font-semibold text-[var(--cg-text)]">
                            {f.title}
                          </div>
                          <div className="mt-0.5 truncate text-[11px] text-[var(--cg-text-muted)]">
                            {f.risk_reasons?.[0] ?? f.recommendation}
                          </div>
                        </td>
                        <td className="py-3.5 pr-3">
                          <div className="font-medium text-[var(--cg-text)]">
                            {f.resource_name}
                          </div>
                          <div className="text-[11px] text-[var(--cg-text-muted)]">
                            {RESOURCE_TYPE_LABELS[f.resource_type] ?? f.resource_type}
                          </div>
                        </td>
                        <td className="py-3.5 pr-3">
                          <Badge variant={f.source === "ENGINE" ? "info" : "muted"}>
                            {f.source}
                          </Badge>
                        </td>
                        <td className="py-3.5 pr-3">
                          <PriorityBadge priority={f.priority} />
                        </td>
                        <td className="py-3.5 pr-3">
                          <SeverityBadge severity={f.severity} />
                        </td>
                        <td className="py-3.5 pr-3 font-mono font-bold text-[var(--cg-text)]">
                          {f.risk_score.toFixed(1)}
                        </td>
                        <td className="py-3.5 pr-3">
                          <StatusBadge status={f.status} />
                        </td>
                        <td className="py-3.5 pr-3 text-[var(--cg-text-muted)]">
                          <div>{formatShortDate(f.detected_at)}</div>
                          {f.last_detected_at && (
                            <div className="text-[10px]">
                              Last: {formatShortDate(f.last_detected_at)}
                            </div>
                          )}
                        </td>
                        <td className="py-3.5 text-right">
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() => openDetail(f.id)}
                          >
                            <Eye className="h-3.5 w-3.5" />
                            View
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <TablePagination
                page={page}
                pageSize={pageSize}
                total={total}
                totalPages={totalPages}
                onPageChange={setPage}
                onPageSizeChange={(nextSize) => {
                  setPageSize(nextSize);
                  setPage(1);
                }}
              />
            </>
          )}
        </CardContent>
      </Card>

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
