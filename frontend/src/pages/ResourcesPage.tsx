import { useCallback, useEffect, useState } from "react";
import { Eye, Search, Server } from "lucide-react";
import { ResourceDetailDialog } from "@/components/resources/ResourceDetailDialog";
import { Badge, PriorityBadge, ResourceRiskBadge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import {
  EmptyState,
  ErrorState,
  SimulatedDataNotice,
  TableLoadingState,
} from "@/components/ui/states";
import { TablePagination } from "@/components/ui/pagination";
import { formatShortDate, RESOURCE_TYPE_LABELS } from "@/lib/utils";
import { api } from "@/services/api";
import type { CloudResource, CloudResourceDetail } from "@/types/api";

const RESOURCE_TABS = [
  { key: "ALL", label: "All Resources" },
  { key: "S3_BUCKET", label: "S3 Buckets" },
  { key: "IAM_USER", label: "IAM Users" },
  { key: "IAM_POLICY", label: "IAM Policies" },
  { key: "EC2_INSTANCE", label: "EC2 Instances" },
  { key: "SECURITY_GROUP", label: "Security Groups" },
];

export function ResourcesPage() {
  const [resources, setResources] = useState<CloudResource[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [resourceType, setResourceType] = useState("ALL");
  const [securityStatus, setSecurityStatus] = useState("ALL");
  const [region, setRegion] = useState("ALL");

  const [detailOpen, setDetailOpen] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [selectedResource, setSelectedResource] =
    useState<CloudResourceDetail | null>(null);

  const fetchResources = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getResources({
        search: search || undefined,
        resource_type: resourceType,
        security_status: securityStatus,
        region,
        page,
        page_size: pageSize,
      });
      setResources(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to fetch simulated cloud resources."
      );
    } finally {
      setLoading(false);
    }
  }, [search, resourceType, securityStatus, region, page, pageSize]);

  useEffect(() => {
    void fetchResources();
  }, [fetchResources]);

  const openDetail = async (resourceId: number) => {
    setDetailOpen(true);
    setDetailLoading(true);
    setSelectedResource(null);
    try {
      const detail = await api.getResourceDetail(resourceId);
      setSelectedResource(detail);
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
              Simulated Cloud Resource Inventory
            </h2>
            <SimulatedDataNotice label="Simulated Resources" />
          </div>
          <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
            Displaying {total} simulated local cloud resources. Operating in
            LOCAL_SIMULATION mode with no live AWS API calls.
          </p>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {RESOURCE_TABS.map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => {
              setResourceType(tab.key);
              setPage(1);
            }}
            className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors ${
              resourceType === tab.key
                ? "border-[var(--cg-primary)] bg-[var(--cg-primary)] text-[#FFFFFF]"
                : "border-[var(--cg-border)] bg-[var(--cg-surface)] text-[var(--cg-text-muted)] hover:text-[var(--cg-text)]"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <Card>
        <CardHeader className="gap-3 sm:flex-row sm:items-center sm:justify-between">
          <CardTitle className="flex items-center gap-2">
            <Server className="h-4 w-4 text-[var(--cg-primary)]" />
            Resource Directory ({total})
          </CardTitle>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="relative w-full sm:w-60">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--cg-text-muted)]" />
              <Input
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
                placeholder="Search resource or ARN..."
                className="pl-8 text-xs"
              />
            </div>

            <Select
              value={securityStatus}
              onChange={(e) => {
                setSecurityStatus(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by security status"
              className="text-xs"
            >
              <option value="ALL">All Statuses</option>
              <option value="SECURE">Secure</option>
              <option value="MISCONFIGURED">Misconfigured</option>
            </Select>

            <Select
              value={region}
              onChange={(e) => {
                setRegion(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by region"
              className="text-xs"
            >
              <option value="ALL">All Regions</option>
              <option value="us-east-1">us-east-1</option>
              <option value="us-west-2">us-west-2</option>
              <option value="eu-west-1">eu-west-1</option>
              <option value="global">global</option>
            </Select>
          </div>
        </CardHeader>

        <CardContent>
          {error ? (
            <ErrorState message={error} onRetry={fetchResources} />
          ) : loading ? (
            <TableLoadingState rows={6} />
          ) : resources.length === 0 ? (
            <EmptyState
              title="No matching simulated resources"
              description="Adjust your search term or category filters to view seeded demonstration resources."
              actionLabel="Clear Filters"
              onAction={() => {
                setSearch("");
                setResourceType("ALL");
                setSecurityStatus("ALL");
                setRegion("ALL");
                setPage(1);
              }}
            />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-[var(--cg-border)] text-[11px] uppercase tracking-wider text-[var(--cg-text-muted)]">
                    <th className="pb-3 pr-4 font-semibold">Resource Name</th>
                    <th className="pb-3 pr-4 font-semibold">Resource Type</th>
                    <th className="pb-3 pr-4 font-semibold">Region</th>
                    <th className="pb-3 pr-4 font-semibold">Environment</th>
                    <th className="pb-3 pr-4 font-semibold">Security Status</th>
                    <th className="pb-3 pr-4 font-semibold">Resource Risk (0–100)</th>
                    <th className="pb-3 pr-4 font-semibold">Last Assessed</th>
                    <th className="pb-3 text-right font-semibold">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--cg-border)]">
                  {resources.map((res) => (
                    <tr
                      key={res.id}
                      className="hover:bg-[var(--cg-elevated)] transition-colors"
                    >
                      <td className="py-3.5 pr-4">
                        <div className="font-semibold text-[var(--cg-text)]">
                          {res.resource_name}
                        </div>
                        <div className="mt-0.5 max-w-[260px] truncate font-mono text-[10px] text-[var(--cg-text-muted)]">
                          {res.resource_identifier}
                        </div>
                      </td>
                      <td className="py-3.5 pr-4">
                        <Badge variant="default">
                          {RESOURCE_TYPE_LABELS[res.resource_type] ?? res.resource_type}
                        </Badge>
                      </td>
                      <td className="py-3.5 pr-4 font-mono text-[var(--cg-text-muted)]">
                        {res.region}
                      </td>
                      <td className="py-3.5 pr-4 text-[var(--cg-text-muted)]">
                        {res.environment}
                      </td>
                      <td className="py-3.5 pr-4">
                        <div className="flex items-center gap-2">
                          <StatusBadge status={res.security_status} />
                          {res.open_findings_count > 0 && (
                            <span className="text-[11px] font-medium text-[var(--cg-text-muted)]">
                              ({res.open_findings_count})
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="py-3.5 pr-4">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <ResourceRiskBadge score={res.risk_score} grade={res.risk_grade} />
                          {res.highest_priority && (
                            <PriorityBadge priority={res.highest_priority} />
                          )}
                        </div>
                      </td>
                      <td className="py-3.5 pr-4 text-[var(--cg-text-muted)]">
                        {formatShortDate(res.updated_at)}
                      </td>
                      <td className="py-3.5 text-right">
                        <Button
                          variant="secondary"
                          size="sm"
                          onClick={() => openDetail(res.id)}
                        >
                          <Eye className="h-3.5 w-3.5" />
                          Inspect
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

      <ResourceDetailDialog
        resource={selectedResource}
        loading={detailLoading}
        open={detailOpen}
        onOpenChange={setDetailOpen}
        onResourceUpdated={(updated) => {
          setSelectedResource(updated);
          void fetchResources();
        }}
      />
    </div>
  );
}
