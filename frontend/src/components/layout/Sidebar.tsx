import * as Tooltip from "@radix-ui/react-tooltip";
import {
  Activity,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  FileBarChart2,
  History,
  LayoutDashboard,
  ScrollText,
  Server,
  Settings,
  ShieldAlert,
  Wrench,
  X,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import { CloudGuardInfrastructure3D } from "@/components/brand/CloudGuardInfrastructure3D";
import { cn } from "@/lib/utils";

interface NavItem {
  label: string;
  to: string;
  icon: React.ComponentType<{ className?: string }>;
}

interface NavGroup {
  title: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    title: "OVERVIEW",
    items: [
      { label: "Dashboard", to: "/dashboard", icon: LayoutDashboard },
    ],
  },
  {
    title: "CLOUD MANAGEMENT",
    items: [
      { label: "Cloud Resources", to: "/resources", icon: Server },
      { label: "Security Findings", to: "/findings", icon: ShieldAlert },
      { label: "Scan History", to: "/scans", icon: History },
    ],
  },
  {
    title: "SECURITY OPERATIONS",
    items: [
      { label: "Security Monitoring", to: "/monitoring", icon: Activity },
      { label: "Compliance", to: "/compliance", icon: ClipboardCheck },
      { label: "Remediation Centre", to: "/remediation", icon: Wrench },
      { label: "Reports", to: "/reports", icon: FileBarChart2 },
      { label: "Audit Logs", to: "/audit-logs", icon: ScrollText },
    ],
  },
  {
    title: "SYSTEM",
    items: [{ label: "Settings", to: "/settings", icon: Settings }],
  },
];

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export function Sidebar({
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
}: SidebarProps) {
  const sidebarContent = (isMobile: boolean) => {
    const isCompact = !isMobile && collapsed;

    return (
      <div className="flex h-full flex-col border-r border-[var(--cg-border)] bg-[var(--cg-sidebar)] transition-colors">
        {/* Brand Header */}
        <div
          className={cn(
            "flex h-16 items-center border-b border-[var(--cg-border)] px-3.5",
            isCompact ? "justify-center" : "justify-between"
          )}
        >
          <div className="flex items-center gap-3 overflow-hidden">
            <CloudGuardInfrastructure3D variant="mini" size="sm" />
            {!isCompact && (
              <div className="min-w-0">
                <div className="truncate font-display text-sm font-bold tracking-tight text-[var(--cg-text)]">
                  CloudGuard
                </div>
                <div className="truncate text-[11px] text-[var(--cg-text-muted)]">
                  Cloud Security Platform
                </div>
              </div>
            )}
          </div>

          {isMobile ? (
            <button
              type="button"
              onClick={onCloseMobile}
              className="rounded-lg p-1.5 text-[var(--cg-text-muted)] hover:bg-[var(--cg-elevated)] hover:text-[var(--cg-text)]"
              aria-label="Close navigation menu"
            >
              <X className="h-4 w-4" />
            </button>
          ) : (
            !isCompact && (
              <button
                type="button"
                onClick={onToggleCollapse}
                className="rounded-lg p-1.5 text-[var(--cg-text-muted)] hover:bg-[var(--cg-elevated)] hover:text-[var(--cg-primary)] transition-colors"
                aria-label="Collapse sidebar"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
            )
          )}
        </div>

        {/* Navigation Groups */}
        <Tooltip.Provider delayDuration={120}>
          <nav className="flex-1 space-y-5 overflow-y-auto px-2.5 py-4" aria-label="Primary">
            {NAV_GROUPS.map((group) => (
              <div key={group.title} className="space-y-1">
                {!isCompact ? (
                  <div className="px-2.5 pb-1 text-[10px] font-semibold tracking-wider text-[var(--cg-text-muted)]">
                    {group.title}
                  </div>
                ) : (
                  <div className="mx-auto my-2 h-px w-6 bg-[var(--cg-border)]" />
                )}

                {group.items.map((item) => {
                  const Icon = item.icon;
                  const linkNode = (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      onClick={() => {
                        if (isMobile) onCloseMobile();
                      }}
                      className={({ isActive }) =>
                        cn(
                          "group relative flex items-center gap-3 rounded-lg px-2.5 py-2 text-[13px] font-medium transition-colors duration-150",
                          isCompact && "justify-center px-2",
                          isActive
                            ? "bg-[var(--cg-primary)]/12 text-[var(--cg-primary)] font-semibold"
                            : "text-[var(--cg-navy-secondary)] hover:bg-[var(--cg-elevated)] hover:text-[var(--cg-text)]"
                        )
                      }
                    >
                      {({ isActive }) => (
                        <>
                          {isActive && !isCompact && (
                            <span className="absolute left-0 top-1.5 bottom-1.5 w-0.5 rounded-r bg-[var(--cg-primary)]" />
                          )}
                          <Icon
                            className={cn(
                              "h-4 w-4 shrink-0 transition-colors",
                              isActive
                                ? "text-[var(--cg-primary)]"
                                : "text-[var(--cg-text-muted)] group-hover:text-[var(--cg-text)]"
                            )}
                          />
                          {!isCompact && <span className="truncate">{item.label}</span>}
                        </>
                      )}
                    </NavLink>
                  );

                  if (isCompact) {
                    return (
                      <Tooltip.Root key={item.to}>
                        <Tooltip.Trigger asChild>{linkNode}</Tooltip.Trigger>
                        <Tooltip.Portal>
                          <Tooltip.Content
                            side="right"
                            sideOffset={10}
                            className="z-50 rounded-md border border-[var(--cg-border)] bg-[var(--cg-elevated)] px-2.5 py-1.5 text-xs font-medium text-[var(--cg-text)] shadow-md"
                          >
                            {item.label}
                            <Tooltip.Arrow className="fill-[var(--cg-elevated)]" />
                          </Tooltip.Content>
                        </Tooltip.Portal>
                      </Tooltip.Root>
                    );
                  }

                  return linkNode;
                })}
              </div>
            ))}
          </nav>
        </Tooltip.Provider>

        {/* Footer / Expand button + Simulation Status */}
        <div className="border-t border-[var(--cg-border)] p-3">
          {isCompact ? (
            <button
              type="button"
              onClick={onToggleCollapse}
              className="flex w-full items-center justify-center rounded-lg p-2 text-[var(--cg-text-muted)] hover:bg-[var(--cg-elevated)] hover:text-[var(--cg-primary)] transition-colors"
              aria-label="Expand sidebar"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          ) : (
            <div className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-2.5">
              <div className="flex items-center justify-between text-[11px] font-semibold text-[var(--cg-text)]">
                <span className="flex items-center gap-1.5">
                  <Activity className="h-3.5 w-3.5 text-[var(--cg-accent)]" />
                  Local Simulation
                </span>
                <span className="rounded bg-[var(--cg-primary)]/12 px-1.5 py-0.5 text-[10px] text-[var(--cg-primary)]">
                  v1.0
                </span>
              </div>
              <p className="mt-1 text-[10px] leading-relaxed text-[var(--cg-text-muted)]">
                AWS connection: Not configured. Using local SQLite simulation data.
              </p>
            </div>
          )}
        </div>
      </div>
    );
  };

  return (
    <>
      <aside
        className={cn(
          "hidden shrink-0 transition-[width] duration-200 lg:block",
          collapsed ? "w-[72px]" : "w-64"
        )}
      >
        <div className="sticky top-0 h-screen">{sidebarContent(false)}</div>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 backdrop-blur-xs"
            style={{ backgroundColor: "var(--cg-overlay)" }}
            onClick={onCloseMobile}
          />
          <aside className="relative z-10 h-full w-64">{sidebarContent(true)}</aside>
        </div>
      )}
    </>
  );
}
