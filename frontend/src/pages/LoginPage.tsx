import { useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import {
  AlertCircle,
  ArrowLeft,
  Eye,
  EyeOff,
  Info,
  Lock,
  Mail,
} from "lucide-react";
import { Link } from "react-router-dom";
import { CloudGuardInfrastructure3D } from "@/components/brand/CloudGuardInfrastructure3D";
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import { api } from "@/services/api";
import type { AuthLoginResponse } from "@/types/api";

interface LoginPageProps {
  onLoginSuccess: (auth: AuthLoginResponse, remember: boolean) => void;
}

export function LoginPage({ onLoginSuccess }: LoginPageProps) {
  const prefersReducedMotion = useReducedMotion();
  const [email, setEmail] = useState("admin@cloudguard.local");
  const [password, setPassword] = useState("CloudGuard@Demo1");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const auth = await api.demoLogin(email, password);
      onLoginSuccess(auth, rememberMe);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to sign in to the local demo workspace."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid min-h-[100svh] w-full grid-cols-1 bg-[var(--cg-bg)] font-sans text-[var(--cg-text)] transition-colors lg:grid-cols-12">
      {/* LEFT: Brand Identity + Supporting 3D Infrastructure Visual */}
      <div className="flex flex-col justify-between border-b border-[var(--cg-border)] bg-[var(--cg-surface)] px-6 py-8 transition-colors sm:px-10 lg:col-span-6 lg:border-b-0 lg:border-r lg:px-14 lg:py-10">
        <div className="flex items-center justify-between gap-4">
          <Link to="/welcome" className="flex items-center gap-3" aria-label="CloudGuard Home">
            <CloudGuardInfrastructure3D variant="mini" size="sm" />
            <span className="font-display text-lg font-bold tracking-tight text-[var(--cg-text)]">
              CloudGuard
            </span>
          </Link>

          <div className="flex items-center gap-2">
            <ThemeToggle />
            <Link
              to="/welcome"
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-elevated)] px-3 py-1.5 text-xs font-medium text-[var(--cg-navy-secondary)] hover:border-[var(--cg-primary)]/40 hover:text-[var(--cg-text)] transition-colors"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to overview
            </Link>
          </div>
        </div>

        <motion.div
          initial={prefersReducedMotion ? false : { y: 10 }}
          animate={{ y: 0 }}
          transition={{ duration: 0.35 }}
          className="my-8 flex flex-col items-center text-center lg:my-0"
        >
          <span className="text-[11px] font-semibold uppercase tracking-wider text-[var(--cg-primary)]">
            Clarity Above Complexity
          </span>
          <h1 className="mt-3 max-w-md font-display text-3xl font-bold tracking-tight text-[var(--cg-text)] sm:text-4xl">
            Intelligent Cloud Security Management
          </h1>
          <p className="mt-3 max-w-md text-sm leading-relaxed text-[var(--cg-text-muted)]">
            Inspect simulated cloud posture, prioritise configuration risks, and
            review administrator-approved remediation workflows.
          </p>

          <div className="mt-6 w-full max-w-[390px]">
            <CloudGuardInfrastructure3D variant="compact" />
          </div>
        </motion.div>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--cg-border)] pt-4 text-xs text-[var(--cg-text-muted)]">
          <span>Environment: Local Simulation</span>
          <span>Cloud connection: Not configured</span>
        </div>
      </div>

      {/* RIGHT: Clean Focused Login Panel */}
      <div className="flex flex-col justify-center px-5 py-10 sm:px-10 lg:col-span-6 lg:px-14">
        <motion.div
          initial={prefersReducedMotion ? false : { y: 10 }}
          animate={{ y: 0 }}
          transition={{ duration: 0.35 }}
          className="cg-card mx-auto w-full max-w-md rounded-2xl p-6 sm:p-8"
          style={{ boxShadow: "var(--cg-shadow-md)" }}
        >
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="font-display text-2xl font-bold tracking-tight text-[var(--cg-text)]">
                Welcome back
              </h2>
              <p className="mt-1 text-xs text-[var(--cg-text-muted)]">
                Sign in to open the CloudGuard Security Console.
              </p>
            </div>
            <CloudGuardInfrastructure3D variant="mini" size="md" />
          </div>

          {/* Demo Environment Notice */}
          <div className="mt-5 rounded-xl border border-[var(--cg-primary)]/25 bg-[var(--cg-elevated)] px-3.5 py-3 text-xs">
            <div className="flex items-center gap-2 font-semibold text-[var(--cg-text)]">
              <Info className="h-4 w-4 shrink-0 text-[var(--cg-primary)]" />
              Local Demonstration Environment
            </div>
            <p className="mt-1 text-[11px] leading-relaxed text-[var(--cg-text-muted)]">
              Uses the seeded local SQLite administrator account for demonstration.
              No external AWS infrastructure is connected.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label
                htmlFor="login-email"
                className="mb-1.5 block text-xs font-semibold text-[var(--cg-text)]"
              >
                Email
              </label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--cg-text-muted)]" />
                <input
                  id="login-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="admin@cloudguard.local"
                  className="flex h-11 w-full rounded-xl border border-[var(--cg-border)] bg-[var(--cg-surface)] pl-9 pr-3 text-sm text-[var(--cg-text)] placeholder:text-[var(--cg-text-muted)]/70 focus-visible:border-[var(--cg-primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--cg-primary)]/25 transition-colors"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="mb-1.5 block text-xs font-semibold text-[var(--cg-text)]"
              >
                Password
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--cg-text-muted)]" />
                <input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter demo password"
                  className="flex h-11 w-full rounded-xl border border-[var(--cg-border)] bg-[var(--cg-surface)] pl-9 pr-10 text-sm text-[var(--cg-text)] placeholder:text-[var(--cg-text-muted)]/70 focus-visible:border-[var(--cg-primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--cg-primary)]/25 transition-colors"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-lg p-1.5 text-[var(--cg-text-muted)] hover:bg-[var(--cg-elevated)] hover:text-[var(--cg-text)] transition-colors"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between text-xs">
              <label className="flex cursor-pointer items-center gap-2 text-[var(--cg-text-muted)]">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  className="h-3.5 w-3.5 rounded border-[var(--cg-border)] accent-[var(--cg-primary)]"
                />
                Remember me
              </label>

              <button
                type="button"
                onClick={() => {
                  setEmail("admin@cloudguard.local");
                  setPassword("CloudGuard@Demo1");
                  setError(null);
                }}
                className="font-semibold text-[var(--cg-primary)] hover:underline"
              >
                Reset demo creds
              </button>
            </div>

            {error && (
              <div
                role="alert"
                className="flex items-start gap-2 rounded-xl border border-[var(--cg-critical)]/40 bg-[var(--cg-critical)]/10 p-3 text-xs text-[var(--cg-critical-text)]"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[var(--cg-critical)]" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="flex h-11 w-full items-center justify-center rounded-xl bg-[var(--cg-primary)] px-4 text-sm font-semibold text-[#FFFFFF] shadow-sm hover:bg-[var(--cg-primary-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--cg-primary)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--cg-surface)] disabled:pointer-events-none disabled:opacity-60 transition-colors"
            >
              {loading ? "Signing in..." : "Sign in"}
            </button>
          </form>

          {/* Secondary, visually quiet seeded demo credentials footnote */}
          <div className="mt-6 border-t border-[var(--cg-border)] pt-4 text-center text-[11px] text-[var(--cg-text-muted)]">
            <span>Demo account: </span>
            <code className="font-mono text-[var(--cg-text)]/85">
              admin@cloudguard.local
            </code>
            <span className="mx-1.5">·</span>
            <code className="font-mono text-[var(--cg-text)]/85">
              CloudGuard@Demo1
            </code>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
