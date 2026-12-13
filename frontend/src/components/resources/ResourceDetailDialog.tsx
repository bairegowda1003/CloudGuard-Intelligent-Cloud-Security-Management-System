import { useCallback, useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, History, Info, Pencil, Save, X } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Badge, PriorityBadge, ResourceRiskBadge, SeverityBadge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/input";
import { SimulatedDataNotice } from "@/components/ui/states";
import { formatDateTime, RESOURCE_TYPE_LABELS } from "@/lib/utils";
import { api } from "@/services/api";
import type {
  CloudResourceDetail,
  ResourceTimelineResponse,
  S3BucketEditableConfig,
} from "@/types/api";

interface ResourceDetailDialogProps {
  resource: CloudResourceDetail | null;
  loading: boolean;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onResourceUpdated?: (updated: CloudResourceDetail) => void;
}

function deriveS3FormState(
  config: Record<string, unknown>
): S3BucketEditableConfig {
  const rawEnc = String(config.encryption ?? "NONE").trim().toUpperCase();
  let encryption: S3BucketEditableConfig["encryption"] = "NONE";
  if (rawEnc === "AWS_KMS" || rawEnc.includes("KMS")) {
    encryption = "AWS_KMS";
  } else if (rawEnc === "AES256" || rawEnc.includes("AES")) {
    encryption = "AES256";
  }

  const rawAcl = String(config.acl ?? "private").trim().toLowerCase();
  const acl: S3BucketEditableConfig["acl"] =
    rawAcl === "public-read" ? "public-read" : "private";

  const rawVer = String(config.versioning ?? "Suspended").trim();
  const versioning: S3BucketEditableConfig["versioning"] =
    rawVer === "Enabled" ? "Enabled" : "Suspended";

  return {
    simulated: true,
    public_access_block: Boolean(config.public_access_block),
    acl,
    encryption,
    versioning,
    server_access_logging: Boolean(config.server_access_logging),
  };
}

export function ResourceDetailDialog({
  resource,
  loading,
  open,
  onOpenChange,
  onResourceUpdated,
}: ResourceDetailDialogProps) {
  const [editing, setEditing] = useState(false);
  const [formState, setFormState] = useState<S3BucketEditableConfig>({
    simulated: true,
    public_access_block: false,
    acl: "private",
    encryption: "NONE",
    versioning: "Suspended",
    server_access_logging: false,
  });
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saveSuccess, setSaveSuccess] = useState<string | null>(null);

  const [timeline, setTimeline] = useState<ResourceTimelineResponse | null>(null);
  const [timelineLoading, setTimelineLoading] = useState(false);
  const [timelineError, setTimelineError] = useState<string | null>(null);
  const [includeRedetected, setIncludeRedetected] = useState(false);

  const fetchTimeline = useCallback(
    async (resourceId: number, includeRepeat: boolean) => {
      setTimelineLoading(true);
      setTimelineError(null);
      try {
        const res = await api.getResourceTimeline(resourceId, {
          include_redetected: includeRepeat,
        });
        setTimeline(res);
      } catch (err) {
        setTimelineError(
          err instanceof Error
            ? err.message
            : "Failed to load resource activity timeline."
        );
      } finally {
        setTimelineLoading(false);
      }
    },
    []
  );

  const canEdit = Boolean(
    resource &&
      resource.resource_type === "S3_BUCKET" &&
      resource.provider === "LOCAL_SIMULATION" &&
      resource.configuration?.simulated === true
  );

  useEffect(() => {
    setEditing(false);
    setSaveError(null);
    setSaveSuccess(null);
    if (resource && resource.resource_type === "S3_BUCKET") {
      setFormState(deriveS3FormState(resource.configuration ?? {}));
    }
    if (open && resource?.id) {
      void fetchTimeline(resource.id, includeRedetected);
    } else if (!open) {
      setTimeline(null);
      setTimelineError(null);
    }
  }, [resource?.id, open, includeRedetected, fetchTimeline]);

  const handleOpenEdit = () => {
    if (!resource) return;
    setFormState(deriveS3FormState(resource.configuration ?? {}));
    setSaveError(null);
    setSaveSuccess(null);
    setEditing(true);
  };

  const handleCancelEdit = () => {
    if (resource) {
      setFormState(deriveS3FormState(resource.configuration ?? {}));
    }
    setSaveError(null);
    setEditing(false);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resource || !canEdit) return;

    if (
      !["private", "public-read"].includes(formState.acl) ||
      !["NONE", "AES256", "AWS_KMS"].includes(formState.encryption) ||
      !["Enabled", "Suspended"].includes(formState.versioning)
    ) {
      setSaveError("Invalid S3 configuration value selected.");
      return;
    }

    setSaving(true);
    setSaveError(null);
    setSaveSuccess(null);
    try {
      const updated = await api.updateResourceConfiguration(
        resource.id,
        formState
      );
      setEditing(false);
      setSaveSuccess(
        "Simulated configuration saved and audited. Run a new security assessment in Scan History or Dashboard to re-evaluate findings."
      );
      onResourceUpdated?.(updated);
      void fetchTimeline(resource.id, includeRedetected);
    } catch (err) {
      setSaveError(
        err instanceof Error
          ? err.message
          : "Failed to save simulated resource configuration."
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[88vh] max-w-2xl overflow-y-auto">
        {loading || !resource ? (
          <div className="py-10 text-center text-sm text-[var(--cg-text-muted)]">
            Loading simulated resource details...
          </div>
        ) : (
          <div className="space-y-5">
            <DialogHeader>
              <div className="flex flex-wrap items-center gap-2">
                <SimulatedDataNotice label="Simulated Cloud Resource" />
                <StatusBadge status={resource.security_status} />
                <ResourceRiskBadge score={resource.risk_score} grade={resource.risk_grade} />
                {resource.highest_priority && (
                  <PriorityBadge priority={resource.highest_priority} />
                )}
              </div>
              <DialogTitle className="mt-2">{resource.resource_name}</DialogTitle>
              <DialogDescription>
                {RESOURCE_TYPE_LABELS[resource.resource_type] ?? resource.resource_type}{" "}
                · {resource.region} · {resource.environment}
              </DialogDescription>
            </DialogHeader>

            <div className="grid grid-cols-1 gap-3 rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-4 text-xs sm:grid-cols-2">
              <div>
                <div className="text-[var(--cg-text-muted)]">Resource Identifier</div>
                <div className="mt-1 break-all font-mono font-medium text-[var(--cg-primary)]">
                  {resource.resource_identifier}
                </div>
              </div>
              <div>
                <div className="text-[var(--cg-text-muted)]">Account / Provider</div>
                <div className="mt-1 font-semibold text-[var(--cg-text)]">
                  {resource.account_name} ({resource.provider})
                </div>
              </div>
              <div>
                <div className="text-[var(--cg-text-muted)]">Last Assessed / Updated</div>
                <div className="mt-1 text-[var(--cg-text)]">
                  {formatDateTime(resource.updated_at)}
                </div>
              </div>
              <div>
                <div className="text-[var(--cg-text-muted)]">Open Findings</div>
                <div className="mt-1 font-bold text-[var(--cg-text)]">
                  {resource.open_findings_count}
                </div>
              </div>
              <div>
                <div className="text-[var(--cg-text-muted)]">Resource Risk Index (0–100)</div>
                <div className="mt-1 font-mono font-bold text-[var(--cg-text)]">
                  {(resource.risk_score ?? 0).toFixed(1)} / 100 ({resource.risk_grade ?? "LOW"})
                </div>
              </div>
            </div>

            {resource.risk_reasons && resource.risk_reasons.length > 0 && (
              <div className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3.5 text-xs">
                <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Resource Risk Rationale
                </div>
                <ul className="space-y-1 text-[var(--cg-text)]">
                  {resource.risk_reasons.map((reason, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[var(--cg-primary)]" />
                      <span>{reason}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {saveSuccess && (
              <div className="flex items-start gap-2 rounded-xl border border-[var(--cg-success)]/40 bg-[var(--cg-success)]/12 p-3 text-xs text-[var(--cg-success)]">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{saveSuccess}</span>
              </div>
            )}

            <div>
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  Simulated Configuration Snapshot
                </h4>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant={resource.configuration_valid ? "secure" : "warning"}>
                    {resource.configuration_valid
                      ? "Config Validated"
                      : "Config Validation Warning"}
                  </Badge>
                  <Badge variant="muted">LOCAL_SIMULATION</Badge>
                  {canEdit && !editing && (
                    <Button
                      type="button"
                      variant="secondary"
                      size="sm"
                      onClick={handleOpenEdit}
                    >
                      <Pencil className="h-3.5 w-3.5" />
                      Edit Configuration
                    </Button>
                  )}
                </div>
              </div>

              {resource.validation_errors && resource.validation_errors.length > 0 && (
                <div className="mb-2 rounded-lg border border-[var(--cg-warning)]/40 bg-[var(--cg-warning)]/12 p-2.5 text-[11px] text-[var(--cg-warning-text)]">
                  Validation issues: {resource.validation_errors.join("; ")}
                </div>
              )}

              {editing && canEdit ? (
                <form
                  onSubmit={handleSave}
                  className="space-y-4 rounded-xl border border-[var(--cg-primary)]/40 bg-[var(--cg-elevated)] p-4 text-xs"
                >
                  <div className="flex items-start gap-2 rounded-lg border border-[var(--cg-primary)]/30 bg-[var(--cg-surface)] p-2.5 text-[11px] text-[var(--cg-text-muted)]">
                    <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--cg-primary)]" />
                    <span>
                      Editing local SQLite simulation settings only. No live AWS API
                      calls are made, and findings resolve only after running the next
                      assessment.
                    </span>
                  </div>

                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div>
                      <label
                        htmlFor="s3-public-access-block"
                        className="mb-1.5 block font-semibold text-[var(--cg-text)]"
                      >
                        Public Access Block
                      </label>
                      <Select
                        id="s3-public-access-block"
                        value={formState.public_access_block ? "enabled" : "disabled"}
                        onChange={(e) =>
                          setFormState((prev) => ({
                            ...prev,
                            public_access_block: e.target.value === "enabled",
                          }))
                        }
                        className="w-full text-xs"
                      >
                        <option value="enabled">Enabled (Blocked)</option>
                        <option value="disabled">Disabled</option>
                      </Select>
                    </div>

                    <div>
                      <label
                        htmlFor="s3-acl"
                        className="mb-1.5 block font-semibold text-[var(--cg-text)]"
                      >
                        Bucket ACL
                      </label>
                      <Select
                        id="s3-acl"
                        value={formState.acl}
                        onChange={(e) =>
                          setFormState((prev) => ({
                            ...prev,
                            acl: e.target.value as S3BucketEditableConfig["acl"],
                          }))
                        }
                        className="w-full text-xs"
                      >
                        <option value="private">private</option>
                        <option value="public-read">public-read</option>
                      </Select>
                    </div>

                    <div>
                      <label
                        htmlFor="s3-encryption"
                        className="mb-1.5 block font-semibold text-[var(--cg-text)]"
                      >
                        Server-Side Encryption
                      </label>
                      <Select
                        id="s3-encryption"
                        value={formState.encryption}
                        onChange={(e) =>
                          setFormState((prev) => ({
                            ...prev,
                            encryption: e.target
                              .value as S3BucketEditableConfig["encryption"],
                          }))
                        }
                        className="w-full text-xs"
                      >
                        <option value="NONE">NONE</option>
                        <option value="AES256">AES256</option>
                        <option value="AWS_KMS">AWS_KMS</option>
                      </Select>
                    </div>

                    <div>
                      <label
                        htmlFor="s3-versioning"
                        className="mb-1.5 block font-semibold text-[var(--cg-text)]"
                      >
                        Object Versioning
                      </label>
                      <Select
                        id="s3-versioning"
                        value={formState.versioning}
                        onChange={(e) =>
                          setFormState((prev) => ({
                            ...prev,
                            versioning: e.target
                              .value as S3BucketEditableConfig["versioning"],
                          }))
                        }
                        className="w-full text-xs"
                      >
                        <option value="Enabled">Enabled</option>
                        <option value="Suspended">Suspended</option>
                      </Select>
                    </div>

                    <div className="sm:col-span-2">
                      <label
                        htmlFor="s3-access-logging"
                        className="mb-1.5 block font-semibold text-[var(--cg-text)]"
                      >
                        Server Access Logging
                      </label>
                      <Select
                        id="s3-access-logging"
                        value={formState.server_access_logging ? "enabled" : "disabled"}
                        onChange={(e) =>
                          setFormState((prev) => ({
                            ...prev,
                            server_access_logging: e.target.value === "enabled",
                          }))
                        }
                        className="w-full text-xs"
                      >
                        <option value="enabled">Enabled</option>
                        <option value="disabled">Disabled</option>
                      </Select>
                    </div>
                  </div>

                  {saveError && (
                    <div
                      role="alert"
                      className="flex items-start gap-2 rounded-lg border border-[var(--cg-critical)]/40 bg-[var(--cg-critical)]/10 p-2.5 text-xs text-[var(--cg-critical)]"
                    >
                      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                      <span>{saveError}</span>
                    </div>
                  )}

                  <div className="flex justify-end gap-2 border-t border-[var(--cg-border)] pt-3">
                    <Button
                      type="button"
                      variant="secondary"
                      size="sm"
                      disabled={saving}
                      onClick={handleCancelEdit}
                    >
                      <X className="h-3.5 w-3.5" />
                      Cancel
                    </Button>
                    <Button type="submit" size="sm" disabled={saving}>
                      <Save className="h-3.5 w-3.5" />
                      {saving ? "Saving..." : "Save Changes"}
                    </Button>
                  </div>
                </form>
              ) : (
                <pre className="overflow-x-auto rounded-xl border border-[var(--cg-border)] bg-[#0B1220] p-3.5 font-mono text-[11px] text-[#E2E8F0]">
                  {JSON.stringify(resource.configuration, null, 2)}
                </pre>
              )}
            </div>

            <div>
              <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                Associated Findings ({resource.findings.length})
              </h4>
              {resource.findings.length === 0 ? (
                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs text-[var(--cg-text-muted)]">
                  No findings recorded against this simulated resource.
                </div>
              ) : (
                <div className="space-y-2">
                  {resource.findings.map((f) => (
                    <div
                      key={f.id}
                      className="flex items-center justify-between gap-3 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] px-3 py-2.5 text-xs"
                    >
                      <div className="min-w-0">
                        <span className="font-mono font-semibold text-[var(--cg-primary)]">
                          {f.finding_code}
                        </span>{" "}
                        {f.rule_id && (
                          <Badge variant="default" className="mr-1 px-1.5 py-0 text-[9px]">
                            {f.rule_id}
                          </Badge>
                        )}
                        {f.source && (
                          <Badge
                            variant={f.source === "ENGINE" ? "info" : "muted"}
                            className="mr-1 px-1.5 py-0 text-[9px]"
                          >
                            {f.source}
                          </Badge>
                        )}
                        <span className="font-medium text-[var(--cg-text)]">{f.title}</span>
                      </div>
                      <div className="flex shrink-0 items-center gap-2">
                        <span className="font-mono text-[11px] font-semibold text-[var(--cg-text-muted)]">
                          {f.risk_score.toFixed(1)}/10
                        </span>
                        <PriorityBadge priority={f.priority} />
                        <SeverityBadge severity={f.severity} />
                        <StatusBadge status={f.status} />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* P8.2: Resource-Level Activity Timeline */}
            <div>
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--cg-text-muted)]">
                  <History className="h-3.5 w-3.5 text-[var(--cg-primary)]" />
                  Resource Activity Timeline (
                  {timeline ? timeline.total_events : "..."})
                </h4>
                <label className="inline-flex cursor-pointer items-center gap-1.5 text-[11px] text-[var(--cg-text-muted)]">
                  <input
                    type="checkbox"
                    checked={includeRedetected}
                    onChange={(e) => setIncludeRedetected(e.target.checked)}
                    className="h-3 w-3 rounded border-[var(--cg-border)] accent-[var(--cg-primary)]"
                  />
                  Include RE_DETECTED
                </label>
              </div>

              {timelineLoading ? (
                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs text-[var(--cg-text-muted)]">
                  Loading resource activity timeline...
                </div>
              ) : timelineError ? (
                <div
                  role="alert"
                  className="rounded-lg border border-[var(--cg-critical)]/40 bg-[var(--cg-critical)]/10 p-3 text-xs text-[var(--cg-critical)]"
                >
                  {timelineError}
                </div>
              ) : !timeline || timeline.events.length === 0 ? (
                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs text-[var(--cg-text-muted)]">
                  No activity events recorded for this simulated resource yet.
                </div>
              ) : (
                <div className="max-h-64 space-y-2 overflow-y-auto pr-1">
                  {timeline.events.map((ev) => (
                    <div
                      key={ev.event_id}
                      className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-3 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <SeverityBadge severity={ev.severity} />
                          <Badge variant="muted">
                            {ev.category.replace(/_/g, " ")}
                          </Badge>
                          <span className="font-semibold text-[var(--cg-text)]">
                            {ev.title}
                          </span>
                        </div>
                        <span className="text-[10px] text-[var(--cg-text-muted)]">
                          {formatDateTime(ev.timestamp)}
                        </span>
                      </div>
                      <p className="mt-1 text-[11px] text-[var(--cg-text-muted)]">
                        {ev.description}
                      </p>
                      <div className="mt-1 text-[10px] text-[var(--cg-text-muted)]">
                        Actor: {ev.actor} · Event: {ev.event_type}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
