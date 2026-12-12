import { useState } from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import { AuditLogsPage } from "@/pages/AuditLogsPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { FindingsPage } from "@/pages/FindingsPage";
import { LoginPage } from "@/pages/LoginPage";
import { RemediationPage } from "@/pages/RemediationPage";
import { ReportsPage } from "@/pages/ReportsPage";
import { ResourcesPage } from "@/pages/ResourcesPage";
import { ScanHistoryPage } from "@/pages/ScanHistoryPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { WelcomePage } from "@/pages/WelcomePage";
import type { DemoUser } from "@/types/api";

const STORAGE_KEY = "cloudguard_phase1_demo_user";

function loadStoredUser(): DemoUser | null {
  try {
    const raw =
      localStorage.getItem(STORAGE_KEY) ?? sessionStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as DemoUser) : null;
  } catch {
    return null;
  }
}

export function App() {
  const [user, setUser] = useState<DemoUser | null>(() => loadStoredUser());

  const handleLoginSuccess = (loggedInUser: DemoUser, remember: boolean) => {
    setUser(loggedInUser);
    const serialized = JSON.stringify(loggedInUser);
    if (remember) {
      localStorage.setItem(STORAGE_KEY, serialized);
      sessionStorage.removeItem(STORAGE_KEY);
    } else {
      sessionStorage.setItem(STORAGE_KEY, serialized);
      localStorage.removeItem(STORAGE_KEY);
    }
  };

  const handleLogout = () => {
    setUser(null);
    localStorage.removeItem(STORAGE_KEY);
    sessionStorage.removeItem(STORAGE_KEY);
  };

  return (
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
  );
}

export default App;
