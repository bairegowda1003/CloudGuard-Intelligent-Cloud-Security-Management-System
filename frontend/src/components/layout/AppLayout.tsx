import { useState } from "react";
import { Outlet } from "react-router-dom";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopHeader } from "@/components/layout/TopHeader";
import type { DemoUser } from "@/types/api";

interface AppLayoutProps {
  user: DemoUser;
  onLogout: () => void;
}

export function AppLayout({ user, onLogout }: AppLayoutProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="cg-app-shell flex min-h-screen w-full bg-[var(--cg-bg)] text-[var(--cg-text)] transition-colors">
      <Sidebar
        collapsed={collapsed}
        onToggleCollapse={() => setCollapsed((prev) => !prev)}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />
      <div className="cg-app-content flex min-w-0 flex-1 flex-col">
        <TopHeader
          user={user}
          onOpenMobileMenu={() => setMobileOpen(true)}
          onLogout={onLogout}
        />
        <main className="cg-app-main flex-1 p-4 sm:p-6 lg:p-7">
          <div className="cg-app-container mx-auto max-w-[1440px]">
            <Outlet context={{ user }} />
          </div>
        </main>
      </div>
    </div>
  );
}
