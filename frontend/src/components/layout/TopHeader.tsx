import { useState } from "react";
import {
  Bell,
  ChevronRight,
  LogOut,
  Menu,
  Search,
  ShieldCheck,
  UserCircle2,
} from "lucide-react";
import { useLocation, useNavigate } from "react-router-dom";
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import type { DemoUser } from "@/types/api";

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

  const meta = PAGE_META[location.pathname] ?? {
    title: "Security Overview",
    breadcrumb: "CloudGuard",
  };

  const handleGlobalSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = searchTerm.trim();
    if (!trimmed) return;
    navigate(`/findings?search=${encodeURIComponent(trimmed)}`);
    setSearchTerm("");
  };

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

        {/* Notifications */}
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              setShowNotifications((prev) => !prev);
              setShowProfileMenu(false);
            }}
            className="relative flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)] text-[var(--cg-text-muted)] hover:border-[var(--cg-primary)]/50 hover:text-[var(--cg-text)] transition-colors"
            aria-label="Notifications"
          >
            <Bell className="h-4 w-4" />
            <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-[var(--cg-critical)] ring-2 ring-[var(--cg-surface)]" />
          </button>

          {showNotifications && (
            <div
              className="absolute right-0 mt-2 w-80 rounded-xl border border-[var(--cg-border)] bg-[var(--cg-surface)] p-3"
              style={{ boxShadow: "var(--cg-shadow-lg)" }}
            >
              <div className="flex items-center justify-between border-b border-[var(--cg-border)] pb-2">
                <span className="font-display text-xs font-bold text-[var(--cg-text)]">
                  Simulation Notifications
                </span>
                <span className="rounded bg-[var(--cg-primary)]/12 px-1.5 py-0.5 text-[10px] font-semibold text-[var(--cg-primary)]">
                  3 Sample Alerts
                </span>
              </div>
              <div className="mt-2 space-y-2 text-xs">
                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-2.5">
                  <div className="font-semibold text-[var(--cg-critical)]">
                    Critical Finding (Seeded): CG-SIM-001
                  </div>
                  <p className="mt-0.5 text-[11px] text-[var(--cg-text-muted)]">
                    Simulated S3 bucket cg-sim-customer-exports-s3 marked public-read.
                  </p>
                </div>
                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-2.5">
                  <div className="font-semibold text-[var(--cg-warning-text)]">
                    Pending Approval Preview
                  </div>
                  <p className="mt-0.5 text-[11px] text-[var(--cg-text-muted)]">
                    2 remediation preview actions awaiting review in Remediation Centre.
                  </p>
                </div>
                <div className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-2.5">
                  <div className="font-semibold text-[var(--cg-primary)]">
                    Phase 1 Local Mode Active
                  </div>
                  <p className="mt-0.5 text-[11px] text-[var(--cg-text-muted)]">
                    AWS connector is disabled until Phase 2 authorization.
                  </p>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* User Profile Menu (Consistent full display name) */}
        <div className="relative">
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
