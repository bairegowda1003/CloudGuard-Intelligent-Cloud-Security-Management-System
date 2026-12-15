import { useCallback, useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  Bell,
  ChevronRight,
  LogOut,
  Menu,
  RefreshCw,
  Search,
  ShieldCheck,
  UserCircle2,
} from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Badge } from "@/components/ui/badge";
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import { formatDateTime } from "@/lib/utils";
import { api } from "@/services/api";
import type {
  DemoUser,
  MonitoringAlert,
  MonitoringAlertSummary,
} from "@/types/api";

const PAGE_META: Record<string, { title: string; breadcrumb: string }> = {
  "/dashboard": { title: "Security Overview", breadcrumb: "Overview / Dashboard" },
  "/resources": { title: "Cloud Resources", breadcrumb: "Cloud Management / Resources" },
  "/findings": { title: "Security Findings", breadcrumb: "Cloud Management / Findings" },
  "/scans": { title: "Scan History", breadcrumb: "Cloud Management / Scan History" },
  "/monitoring": { title: "Security Monitoring", breadcrumb: "Security Operations / Monitoring" },
  "/compliance": { title: "Compliance Assessment", breadcrumb: "Security Operations / Compliance" },
  "/remediation": { title: "Remediation Centre", breadcrumb: "Security Operations / Remediation" },
  "/reports": { title: "Security Reports", breadcrumb: "Security Operations / Reports" },
  "/audit-logs": { title: "Audit Logs", breadcrumb: "Security Operations / Audit Logs" },
  "/settings": { title: "System Settings", breadcrumb: "System / Settings" },
};

function alertSeverityBadgeVariant(
  severity: string
): "critical" | "high" | "warning" | "info" {
  const upper = severity.toUpperCase();
  if (upper === "CRITICAL") return "critical";
  if (upper === "HIGH") return "high";
  if (upper === "WARNING" || upper === "MEDIUM") return "warning";
  return "info";
}

interface TopHeaderProps {
  user: DemoUser;
  onOpenMobileMenu: () => void;
  onLogout: () => void;
}

export function TopHeader({ user, onOpenMobileMenu, onLogout }: TopHeaderProps) {
  const location = useLocation();
  const navigate = useNavigate();
  const [searchTerm, setSearchTerm] = useState("");
  const [showNotifications, setShowNotifications] = useState(false);
  const [showProfileMenu, setShowProfileMenu] = useState(false);

  const [alerts, setAlerts] = useState<MonitoringAlert[]>([]);
  const [alertSummary, setAlertSummary] = useState<MonitoringAlertSummary>({
    total: 0,
    critical: 0,
    high: 0,
    warning: 0,
    info: 0,
  });
  const [alertsLoading, setAlertsLoading] = useState(true);
  const [alertsError, setAlertsError] = useState<string | null>(null);

  const bellContainerRef = useRef<HTMLDivElement | null>(null);
  const profileContainerRef = useRef<HTMLDivElement | null>(null);

  const meta = PAGE_META[location.pathname] ?? {
    title: "Security Overview",
    breadcrumb: "CloudGuard",
  };

  const fetchAlerts = useCallback(async () => {
    setAlertsLoading(true);
    setAlertsError(null);
    try {
      const res = await api.getMonitoringAlerts();
      setAlerts(res.alerts);
      setAlertSummary(res.summary);
    } catch (err) {
      setAlertsError(
        err instanceof Error ? err.message : "Failed to load live security alerts."
      );
    } finally {
      setAlertsLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchAlerts();
  }, [fetchAlerts, location.pathname]);

  useEffect(() => {
    const handleOutside = (event: MouseEvent) => {
      const target = event.target as Node;
      if (
        bellContainerRef.current &&
        !bellContainerRef.current.contains(target)
      ) {
        setShowNotifications(false);
      }
      if (
        profileContainerRef.current &&
        !profileContainerRef.current.contains(target)
      ) {
        setShowProfileMenu(false);
      }
    };
    const handleEsc = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setShowNotifications(false);
        setShowProfileMenu(false);
      }
    };
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("keydown", handleEsc);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("keydown", handleEsc);
    };
  }, []);

  const handleGlobalSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = searchTerm.trim();
    if (!trimmed) return;
    navigate(`/findings?search=${encodeURIComponent(trimmed)}`);
    setSearchTerm("");
  };

  const hasSevereAlerts = alertSummary.critical > 0 || alertSummary.high > 0;
  const visibleAlerts = alerts.slice(0, 6);

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-[var(--cg-border)] bg-[var(--cg-surface)]/95 px-4 backdrop-blur-sm transition-colors sm:px-6">
      {/* Left: Mobile menu + Title + Breadcrumb */}
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          className="rounded-lg p-2 text-[var(--cg-text-muted)] hover:bg-[var(--cg-elevated)] hover:text-[var(--cg-text)] lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div className="min-w-0">
          <div className="flex items-center gap-1.5 text-[11px] text-[var(--cg-text-muted)]">
            <span>CloudGuard</span>
            <ChevronRight className="h-3 w-3 opacity-60" />
            <span className="truncate font-medium text-[var(--cg-primary)]">
              {meta.breadcrumb}
            </span>
          </div>
          <h1 className="truncate font-display text-base font-bold tracking-tight text-[var(--cg-text)] sm:text-lg">
            {meta.title}
          </h1>
        </div>
      </div>

      {/* Right: Search + Demo badge + Theme Toggle + Notifications + Profile */}
      <div className="flex items-center gap-2 sm:gap-2.5">
        <form onSubmit={handleGlobalSearch} className="relative hidden md:block">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--cg-text-muted)]" />
          <input
            type="search"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search findings, resources..."
            aria-label="Global search"
            className="h-9 w-52 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] pl-9 pr-3 text-xs text-[var(--cg-text)] placeholder:text-[var(--cg-text-muted)] focus:w-64 focus:border-[var(--cg-primary)] focus:bg-[var(--cg-surface)] focus:outline-none focus:ring-2 focus:ring-[var(--cg-primary)]/20 transition-all"
          />
        </form>

        {/* Demo Environment Indicator */}
        <div
          title="Running on local SQLite demonstration environment. No live AWS account connected."
          className="hidden items-center gap-1.5 rounded-full border border-[var(--cg-accent)]/35 bg-[var(--cg-accent)]/12 px-3 py-1 text-[11px] font-semibold text-[var(--cg-accent-text)] xl:inline-flex"
        >
          <span className="h-2 w-2 rounded-full bg-[var(--cg-accent)]" />
          Local Simulation
        </div>

        {/* Light / Dark Theme Toggle */}
        <ThemeToggle />

        {/* Dynamic Security Notifications */}
        <div ref={bellContainerRef} className="relative">
          <button
            type="button"
            onClick={() => {
              const nextOpen = !showNotifications;
              setShowNotifications(nextOpen);
              setShowProfileMenu(false);
              if (nextOpen) {
                void fetchAlerts();
              }
            }}
            className="relative flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)] text-[var(--cg-text-muted)] hover:border-[var(--cg-primary)]/50 hover:text-[var(--cg-text)] transition-colors"
            aria-label={`Security notifications (${alertSummary.total} active)`}
            aria-expanded={showNotifications}
          >
            <Bell className="h-4 w-4" />
            {alertSummary.total > 0 && (
              <span
                className={`absolute -right-1 -top-1 flex h-4 min-w-[1rem] items-center justify-center rounded-full px-1 text-[9px] font-bold text-[#FFFFFF] ring-2 ring-[var(--cg-surface)] ${
                  hasSevereAlerts
                    ? "bg-[var(--cg-critical)]"
                    : "bg-[var(--cg-warning)]"
                }`}
              >
                {alertSummary.total > 99 ? "99+" : alertSummary.total}
              </span>
            )}
          </button>

          {showNotifications && (
            <div
              role="region"
              aria-label="Live security notifications"
              className="absolute right-0 mt-2 w-80 max-w-[calc(100vw-2rem)] rounded-xl border border-[var(--cg-border)] bg-[var(--cg-surface)] p-3 sm:w-96"
              style={{ boxShadow: "var(--cg-shadow-lg)" }}
            >
              <div className="flex items-center justify-between gap-2 border-b border-[var(--cg-border)] pb-2.5">
                <div>
                  <div className="font-display text-xs font-bold text-[var(--cg-text)]">
                    Security Alerts (LOCAL_SIMULATION)
                  </div>
                  <div className="text-[10px] text-[var(--cg-text-muted)]">
                    {alertSummary.critical} Critical · {alertSummary.high} High ·{" "}
                    {alertSummary.warning} Warning · {alertSummary.info} Info
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  <Badge variant={hasSevereAlerts ? "critical" : "info"}>
                    {alertSummary.total} Active
                  </Badge>
                  <button
                    type="button"
                    onClick={() => void fetchAlerts()}
                    disabled={alertsLoading}
                    aria-label="Refresh notifications"
                    className="rounded-md border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-1 text-[var(--cg-text-muted)] hover:text-[var(--cg-text)] disabled:opacity-50"
                  >
                    <RefreshCw
                      className={`h-3 w-3 ${alertsLoading ? "animate-spin" : ""}`}
                    />
                  </button>
                </div>
              </div>

              <div className="mt-2.5 max-h-80 space-y-2 overflow-y-auto pr-0.5 text-xs">
                {alertsLoading && alerts.length === 0 ? (
                  <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-4 text-center text-[11px] text-[var(--cg-text-muted)]">
                    Loading live security alerts...
                  </div>
                ) : alertsError ? (
                  <div
                    role="alert"
                    className="space-y-2 rounded-lg border border-[var(--cg-critical)]/40 bg-[var(--cg-critical)]/10 p-3 text-[11px] text-[var(--cg-critical-text)]"
                  >
                    <div className="flex items-start gap-2">
                      <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--cg-critical)]" />
                      <span>{alertsError}</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => void fetchAlerts()}
                      className="rounded-md border border-[var(--cg-border)] bg-[var(--cg-surface)] px-2.5 py-1 text-[10px] font-semibold text-[var(--cg-text)] hover:border-[var(--cg-primary)]/40"
                    >
                      Retry
                    </button>
                  </div>
                ) : visibleAlerts.length === 0 ? (
                  <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-4 text-center text-[11px] text-[var(--cg-text-muted)]">
                    No active security alerts detected in local simulation.
                  </div>
                ) : (
                  visibleAlerts.map((alert) => (
                    <div
                      key={alert.alert_id}
                      className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-2.5 transition-colors hover:border-[var(--cg-primary)]/40"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-1.5">
                        <div className="flex flex-wrap items-center gap-1">
                          <Badge
                            variant={alertSeverityBadgeVariant(alert.severity)}
                            className="px-1.5 py-0 text-[9px]"
                          >
                            {alert.severity}
                          </Badge>
                          <Badge
                            variant="muted"
                            className="px-1.5 py-0 text-[9px]"
                          >
                            {alert.category.replace(/_/g, " ")}
                          </Badge>
                        </div>
                        <span className="text-[10px] text-[var(--cg-text-muted)]">
                          {formatDateTime(alert.timestamp)}
                        </span>
                      </div>

                      <div className="mt-1 font-semibold text-[var(--cg-text)]">
                        {alert.title}
                      </div>
                      <p className="mt-0.5 line-clamp-2 text-[11px] text-[var(--cg-text-muted)]">
                        {alert.description}
                      </p>

                      <div className="mt-1.5 flex items-center justify-between text-[10px]">
                        <span className="font-mono text-[var(--cg-text-muted)]">
                          {alert.entity_code}
                        </span>
                        <Link
                          to={alert.route}
                          onClick={() => setShowNotifications(false)}
                          className="inline-flex items-center gap-1 font-semibold text-[var(--cg-primary)] hover:underline"
                        >
                          Investigate
                          <ArrowRight className="h-3 w-3" />
                        </Link>
                      </div>
                    </div>
                  ))
                )}
              </div>

              <div className="mt-2.5 flex items-center justify-between border-t border-[var(--cg-border)] pt-2 text-[11px]">
                <Link
                  to="/audit-logs"
                  onClick={() => setShowNotifications(false)}
                  className="font-medium text-[var(--cg-text-muted)] hover:text-[var(--cg-text)] hover:underline"
                >
                  Audit Logs
                </Link>
                <Link
                  to="/monitoring"
                  onClick={() => setShowNotifications(false)}
                  className="inline-flex items-center gap-1 font-semibold text-[var(--cg-primary)] hover:underline"
                >
                  Open Security Monitoring
                  <ArrowRight className="h-3 w-3" />
                </Link>
              </div>
            </div>
          )}
        </div>

        {/* User Profile Menu (Consistent full display name) */}
        <div ref={profileContainerRef} className="relative">
          <button
            type="button"
            onClick={() => {
              setShowProfileMenu((prev) => !prev);
              setShowNotifications(false);
            }}
            className="flex items-center gap-2 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)] px-2.5 py-1.5 text-left hover:border-[var(--cg-primary)]/50 transition-colors"
            aria-label="User profile menu"
          >
            <UserCircle2 className="h-5 w-5 shrink-0 text-[var(--cg-primary)]" />
            <div className="hidden text-left sm:block">
              <div className="whitespace-nowrap text-xs font-semibold text-[var(--cg-text)]">
                {user.full_name}
              </div>
              <div className="text-[10px] text-[var(--cg-text-muted)]">{user.role}</div>
            </div>
          </button>

          {showProfileMenu && (
            <div
              className="absolute right-0 mt-2 w-64 rounded-xl border border-[var(--cg-border)] bg-[var(--cg-surface)] p-3"
              style={{ boxShadow: "var(--cg-shadow-lg)" }}
            >
              <div className="border-b border-[var(--cg-border)] pb-2.5">
                <div className="text-xs font-bold text-[var(--cg-text)]">
                  {user.full_name}
                </div>
                <div className="text-[11px] text-[var(--cg-text-muted)]">
                  {user.email}
                </div>
                <div className="mt-1.5 inline-flex items-center gap-1 rounded bg-[var(--cg-success)]/12 px-2 py-0.5 text-[10px] font-semibold text-[var(--cg-success)]">
                  <ShieldCheck className="h-3 w-3" />
                  Local Demo Session
                </div>
              </div>
              <button
                type="button"
                onClick={onLogout}
                className="mt-2 flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-xs font-semibold text-[var(--cg-critical)] hover:bg-[var(--cg-critical)]/10 transition-colors"
              >
                <LogOut className="h-3.5 w-3.5" />
                Sign out to Login
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
