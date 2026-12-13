import { useEffect, useState } from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import { LoadingState } from "@/components/ui/states";
import { PreferencesProvider } from "@/context/PreferencesContext";
import { AuditLogsPage } from "@/pages/AuditLogsPage";
import { CompliancePage } from "@/pages/CompliancePage";
import { DashboardPage } from "@/pages/DashboardPage";
import { FindingsPage } from "@/pages/FindingsPage";
import { LoginPage } from "@/pages/LoginPage";
import { MonitoringPage } from "@/pages/MonitoringPage";
import { RemediationPage } from "@/pages/RemediationPage";
import { ReportsPage } from "@/pages/ReportsPage";
import { ResourcesPage } from "@/pages/ResourcesPage";
import { ScanHistoryPage } from "@/pages/ScanHistoryPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { WelcomePage } from "@/pages/WelcomePage";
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
            <Route path="dashboard" element={<DashboardPage />} />
            <Route path="resources" element={<ResourcesPage />} />
            <Route path="findings" element={<FindingsPage />} />
            <Route path="scans" element={<ScanHistoryPage />} />
            <Route path="monitoring" element={<MonitoringPage />} />
            <Route path="compliance" element={<CompliancePage />} />
            <Route path="remediation" element={<RemediationPage />} />
            <Route path="reports" element={<ReportsPage />} />
            <Route path="audit-logs" element={<AuditLogsPage />} />
            <Route path="settings" element={<SettingsPage />} />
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
