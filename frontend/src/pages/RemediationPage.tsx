import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Check,
  Info,
  Search,
  Wrench,
  X,
} from "lucide-react";
import { SeverityBadge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  EmptyState,
  ErrorState,
  SimulatedDataNotice,
  TableLoadingState,
} from "@/components/ui/states";
import { formatDateTime, RESOURCE_TYPE_LABELS } from "@/lib/utils";
import { api } from "@/services/api";
import type { RemediationAction } from "@/types/api";

type TabFilter = "ALL" | "PENDING" | "APPROVED" | "COMPLETED" | "REJECTED";

export function RemediationPage() {
  const [items, setItems] = useState<RemediationAction[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [activeTab, setActiveTab] = useState<TabFilter>("ALL");
  const [previewNotice, setPreviewNotice] = useState<string | null>(null);

  const fetchRemediations = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getRemediations({ page: 1, page_size: 50 });
      setItems(res.items);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to load remediation preview records."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchRemediations();
  }, [fetchRemediations]);

  const counts = useMemo(
    () => ({
      ALL: items.length,
      PENDING: items.filter((i) => i.approval_status === "PENDING").length,
      APPROVED: items.filter(
        (i) => i.approval_status === "APPROVED" && i.execution_status !== "SUCCESS"
      ).length,
      COMPLETED: items.filter((i) => i.execution_status === "SUCCESS").length,
      REJECTED: items.filter((i) => i.approval_status === "REJECTED").length,
    }),
    [items]
  );

  const filteredItems = useMemo(() => {
    return items.filter((item) => {
      if (activeTab === "PENDING" && item.approval_status !== "PENDING") return false;
      if (
        activeTab === "APPROVED" &&
        !(item.approval_status === "APPROVED" && item.execution_status !== "SUCCESS")
      ) {
        return false;
      }
      if (activeTab === "COMPLETED" && item.execution_status !== "SUCCESS") return false;
      if (activeTab === "REJECTED" && item.approval_status !== "REJECTED") return false;

      if (search.trim()) {
        const q = search.toLowerCase();
        return (
          item.proposed_action.toLowerCase().includes(q) ||
          item.finding_code.toLowerCase().includes(q) ||
          item.resource_name.toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [items, activeTab, search]);

  const handlePreviewDecision = (
    id: number,
    decision: "APPROVED" | "REJECTED"
  ) => {
    setItems((prev) =>
      prev.map((item) =>
        item.id === id
          ? {
              ...item,
              approval_status: decision,
              approved_by_name: "Aarav Nair (UI Preview)",
              approved_at: new Date().toISOString(),
              execution_result:
                decision === "APPROVED"
                  ? "Visual preview approved only — no live cloud changes executed in Phase 1."
                  : "Visual preview rejected — no cloud changes executed.",
            }
          : item
      )
    );
    setPreviewNotice(
      `Preview updated locally to ${decision}. Real administrator-approved remediation execution is reserved for Phase 2.`
    );
  };

  return (
    <div className="space-y-5">
      <div className="cg-card flex flex-col gap-3 rounded-xl p-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="font-display text-base font-bold text-[var(--cg-text)]">
              Remediation Centre
            </h2>
            <SimulatedDataNotice label="Workflow Preview (Phase 1)" />
          </div>
          <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
            Administrator-approved remediation workflow preview. No live AWS
            modifications are executed in Phase 1.
          </p>
        </div>
      </div>

      <div className="flex items-start gap-3 rounded-xl border border-[var(--cg-warning)]/40 bg-[var(--cg-warning)]/12 p-3.5 text-xs text-[var(--cg-text)]">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-[var(--cg-warning-text)]" />
        <div>
          <span className="font-semibold">Preview Functionality Only:</span>{" "}
          Approve and Reject buttons demonstrate the Phase 2 human-in-the-loop
          review interface locally without altering cloud infrastructure.
          {previewNotice && (
            <div className="mt-1 font-semibold text-[var(--cg-primary)]">{previewNotice}</div>
          )}
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {(
          [
            ["ALL", "All Actions"],
            ["PENDING", "Pending Approval"],
            ["APPROVED", "Approved Actions"],
            ["COMPLETED", "Completed Actions"],
            ["REJECTED", "Rejected Actions"],
          ] as const
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setActiveTab(key)}
            className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors ${
              activeTab === key
                ? "border-[var(--cg-primary)] bg-[var(--cg-primary)] text-[#FFFFFF]"
                : "border-[var(--cg-border)] bg-[var(--cg-surface)] text-[var(--cg-text-muted)] hover:text-[var(--cg-text)]"
            }`}
          >
            {label} ({counts[key]})
          </button>
        ))}
      </div>

      <Card>
        <CardHeader className="gap-3 sm:flex-row sm:items-center sm:justify-between">
          <CardTitle className="flex items-center gap-2">
            <Wrench className="h-4 w-4 text-[var(--cg-primary)]" />
            Remediation Queue ({filteredItems.length})
          </CardTitle>

          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--cg-text-muted)]" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search finding or resource..."
              className="pl-8 text-xs"
            />
          </div>
        </CardHeader>

        <CardContent>
          {error ? (
            <ErrorState message={error} onRetry={fetchRemediations} />
          ) : loading ? (
            <TableLoadingState rows={5} />
          ) : filteredItems.length === 0 ? (
            <EmptyState
              title="No remediation actions in this queue"
              description="Switch tabs or clear your search filter to inspect other seeded remediation preview records."
              actionLabel="Show All Actions"
              onAction={() => {
                setActiveTab("ALL");
                setSearch("");
              }}
            />
          ) : (
            <div className="space-y-3">
              {filteredItems.map((item) => (
                <div
                  key={item.id}
                  className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)]/70 p-4 transition-colors hover:bg-[var(--cg-elevated)]"
                >
                  <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                    <div className="space-y-1.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-bold text-[var(--cg-primary)]">
                          {item.finding_code}
                        </span>
                        <SeverityBadge severity={item.finding_severity} />
                        <StatusBadge status={item.approval_status} />
                        <StatusBadge status={item.execution_status} />
                      </div>

                      <div className="text-sm font-semibold text-[var(--cg-text)]">
                        {item.proposed_action}
                      </div>

                      <div className="text-xs text-[var(--cg-text-muted)]">
                        Resource:{" "}
                        <span className="font-semibold text-[var(--cg-text)]">
                          {item.resource_name}
                        </span>{" "}
                        ({RESOURCE_TYPE_LABELS[item.resource_type] ?? item.resource_type})
                        · Finding: {item.finding_title}
                      </div>

                      {item.execution_result && (
                        <div className="text-[11px] font-medium text-[var(--cg-accent-text)]">
                          Status note: {item.execution_result}
                        </div>
                      )}
                      <div className="text-[11px] text-[var(--cg-text-muted)]">
                        Queued {formatDateTime(item.created_at)}
                        {item.approved_by_name
                          ? ` · Reviewed by ${item.approved_by_name}`
                          : ""}
                      </div>
                    </div>

                    <div className="flex shrink-0 items-center gap-2">
                      {item.approval_status === "PENDING" ? (
                        <>
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() =>
                              handlePreviewDecision(item.id, "APPROVED")
                            }
                            className="border-[var(--cg-success)]/40 text-[var(--cg-success)] hover:bg-[var(--cg-success)]/12"
                          >
                            <Check className="h-3.5 w-3.5" />
                            Approve Preview
                          </Button>
                          <Button
                            size="sm"
                            variant="destructive"
                            onClick={() =>
                              handlePreviewDecision(item.id, "REJECTED")
                            }
                          >
                            <X className="h-3.5 w-3.5" />
                            Reject Preview
                          </Button>
                        </>
                      ) : (
                        <span className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)] px-3 py-1.5 text-[11px] font-medium text-[var(--cg-text-muted)]">
                          Preview Locked ({item.approval_status})
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
