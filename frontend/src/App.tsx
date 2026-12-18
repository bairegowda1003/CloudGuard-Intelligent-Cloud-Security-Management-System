import { Suspense, lazy, useEffect, useState, type ComponentType } from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import { LoadingState } from "@/components/ui/states";
import { PreferencesProvider } from "@/context/PreferencesContext";
import { LoginPage } from "@/pages/LoginPage";
import { WelcomePage } from "@/pages/WelcomePage";

const AuditLogsPage = lazy(() =>
  import("@/pages/AuditLogsPage").then((m) => ({ default: m.AuditLogsPage }))
);
const CompliancePage = lazy(() =>
  import("@/pages/CompliancePage").then((m) => ({ default: m.CompliancePage }))
);
const DashboardPage = lazy(() =>
  import("@/pages/DashboardPage").then((m) => ({ default: m.DashboardPage }))
);
const FindingsPage = lazy(() =>
  import("@/pages/FindingsPage").then((m) => ({ default: m.FindingsPage }))
);
const MonitoringPage = lazy(() =>
  import("@/pages/MonitoringPage").then((m) => ({ default: m.MonitoringPage }))
);
const RemediationPage = lazy(() =>
  import("@/pages/RemediationPage").then((m) => ({ default: m.RemediationPage }))
);
const ReportsPage = lazy(() =>
  import("@/pages/ReportsPage").then((m) => ({ default: m.ReportsPage }))
);
const ResourcesPage = lazy(() =>
  import("@/pages/ResourcesPage").then((m) => ({ default: m.ResourcesPage }))
);
const ScanHistoryPage = lazy(() =>
  import("@/pages/ScanHistoryPage").then((m) => ({ default: m.ScanHistoryPage }))
);
const SettingsPage = lazy(() =>
  import("@/pages/SettingsPage").then((m) => ({ default: m.SettingsPage }))
);

function renderLazyPage(Page: ComponentType) {
  return (
    <Suspense fallback={<LoadingState message="Loading CloudGuard module..." />}>
      <Page />
    </Suspense>
  );
}
import {
  api,
  clearStoredAuthToken,
  getStoredAuthToken,
  setStoredAuthToken,
  setUnauthorizedHandler,
} from "@/services/api";
import type { AuthLoginResponse, DemoUser } from "@/types/api";

export function App() {
  const [user, setUser] = useState<DemoUser | null>(null);
  const [authChecking, setAuthChecking] = useState<boolean>(() =>
    Boolean(getStoredAuthToken())
  );

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setUser(null);
    });
    return () => setUnauthorizedHandler(null);
  }, []);

  useEffect(() => {
    const token = getStoredAuthToken();
    if (!token) {
      clearStoredAuthToken();
      setAuthChecking(false);
      return;
    }

    let cancelled = false;
    api
      .getCurrentUser()
      .then((verifiedUser) => {
        if (!cancelled) {
          setUser(verifiedUser);
        }
      })
      .catch(() => {
        if (!cancelled) {
          clearStoredAuthToken();
          setUser(null);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setAuthChecking(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const handleLoginSuccess = (auth: AuthLoginResponse, remember: boolean) => {
    setStoredAuthToken(auth.access_token, remember);
    setUser(auth.user);
  };

  const handleLogout = () => {
    const token = getStoredAuthToken();
    if (token) {
      void api.logout().catch(() => {
        // Ignore network/expiry errors during client sign-out
      });
    }
    clearStoredAuthToken();
    setUser(null);
  };

  if (authChecking) {
    return (
      <div className="flex min-h-[100svh] w-full items-center justify-center bg-[var(--cg-bg)] text-[var(--cg-text)]">
        <LoadingState message="Verifying CloudGuard authentication session..." />
      </div>
    );
  }

  return (
    <PreferencesProvider isAuthenticated={Boolean(user)}>
      <BrowserRouter>
        <Routes>
        <Route
          path="/welcome"
          element={<WelcomePage isAuthenticated={Boolean(user)} />}
        />
        <Route
          path="/login"
          element={
            user ? (
              <Navigate to="/dashboard" replace />
            ) : (
              <LoginPage onLoginSuccess={handleLoginSuccess} />
            )
          }
        />

        {user ? (
          <Route
            path="/"
            element={<AppLayout user={user} onLogout={handleLogout} />}
          >
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard" element={renderLazyPage(DashboardPage)} />
            <Route path="resources" element={renderLazyPage(ResourcesPage)} />
            <Route path="findings" element={renderLazyPage(FindingsPage)} />
            <Route path="scans" element={renderLazyPage(ScanHistoryPage)} />
            <Route path="monitoring" element={renderLazyPage(MonitoringPage)} />
            <Route path="compliance" element={renderLazyPage(CompliancePage)} />
            <Route path="remediation" element={renderLazyPage(RemediationPage)} />
            <Route path="reports" element={renderLazyPage(ReportsPage)} />
            <Route path="audit-logs" element={renderLazyPage(AuditLogsPage)} />
            <Route path="settings" element={renderLazyPage(SettingsPage)} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Route>
        ) : (
          <>
            <Route path="/" element={<WelcomePage isAuthenticated={false} />} />
            <Route path="*" element={<Navigate to="/login" replace />} />
          </>
        )}
      </Routes>
      </BrowserRouter>
    </PreferencesProvider>
  );
}

export default App;
