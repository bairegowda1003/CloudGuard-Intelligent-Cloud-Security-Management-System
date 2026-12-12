import { lazy, Suspense } from "react";
import { motion, useReducedMotion } from "motion/react";
import { ArrowRight, CheckCircle2, Database, Layers, ShieldCheck, Wrench } from "lucide-react";
import { Link } from "react-router-dom";
import { CloudGuardInfrastructure3D } from "@/components/brand/CloudGuardInfrastructure3D";
import { ThemeToggle } from "@/components/ui/ThemeToggle";

const CloudGuardScene3D = lazy(() =>
  import("@/components/brand/CloudGuardScene3D").then((m) => ({
    default: m.CloudGuardScene3D,
  }))
);

interface WelcomePageProps {
  isAuthenticated?: boolean;
}

const WORKFLOW_STEPS = [
  {
    step: "01",
    title: "Discover cloud resources",
    description:
      "Organise S3 buckets, IAM users, IAM policies, EC2 instances, and security groups in a clean, searchable asset inventory.",
    icon: Layers,
    accent: "text-[var(--cg-primary)] bg-[var(--cg-primary)]/12",
  },
  {
    step: "02",
    title: "Detect security misconfigurations",
    description:
      "Inspect public access settings, encryption gaps, over-privileged roles, and exposed network ports with clear severity and risk scores.",
    icon: ShieldCheck,
    accent: "text-[var(--cg-accent)] bg-[var(--cg-accent)]/12",
  },
  {
    step: "03",
    title: "Review and manage remediation",
    description:
      "Route proposed configuration fixes through an administrator approval workflow with traceable audit logs before changes take effect.",
    icon: Wrench,
    accent: "text-[var(--cg-success)] bg-[var(--cg-success)]/12",
  },
];

export function WelcomePage({ isAuthenticated = false }: WelcomePageProps) {
  const prefersReducedMotion = useReducedMotion();
  const consoleTarget = isAuthenticated ? "/dashboard" : "/login";

  return (
    <div className="min-h-[100svh] w-full overflow-x-hidden bg-[var(--cg-bg)] font-sans text-[var(--cg-text)] transition-colors">
      {/* Navigation */}
      <header className="sticky top-0 z-40 w-full border-b border-[var(--cg-border)] bg-[var(--cg-surface)]/95 backdrop-blur-sm transition-colors">
        <div className="mx-auto flex h-16 w-full max-w-[1440px] items-center justify-between gap-2 px-4 sm:px-8 lg:px-12">
          <Link to="/welcome" className="flex shrink-0 items-center gap-2.5 sm:gap-3" aria-label="CloudGuard Home">
            <CloudGuardInfrastructure3D variant="mini" size="sm" />
            <span className="font-display text-base font-bold tracking-tight text-[var(--cg-text)] sm:text-lg">
              CloudGuard
            </span>
          </Link>

          <nav className="hidden items-center gap-8 text-sm font-medium text-[var(--cg-text-muted)] md:flex">
            <a href="#overview" className="hover:text-[var(--cg-text)] transition-colors">
              Overview
            </a>
            <a href="#capabilities" className="hover:text-[var(--cg-text)] transition-colors">
              Capabilities
            </a>
            <a href="#how-it-works" className="hover:text-[var(--cg-text)] transition-colors">
              How it works
            </a>
          </nav>

          <div className="flex shrink-0 items-center gap-2 sm:gap-3">
            <ThemeToggle />
            {!isAuthenticated && (
              <Link
                to="/login"
                className="hidden rounded-lg px-3.5 py-2 text-sm font-medium text-[var(--cg-navy-secondary)] hover:bg-[var(--cg-elevated)] transition-colors sm:inline-flex"
              >
                Sign in
              </Link>
            )}
            <Link
              to={consoleTarget}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--cg-primary)] px-3 py-2 text-xs font-semibold text-[#FFFFFF] shadow-sm hover:bg-[var(--cg-primary-hover)] transition-colors sm:gap-2 sm:px-4 sm:text-sm"
            >
              <span>Enter Console</span>
              <ArrowRight className="h-3.5 w-3.5 sm:h-4 sm:w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section
        id="overview"
        className="cg-hero-backdrop flex min-h-[calc(100svh-4rem)] w-full items-center border-b border-[var(--cg-border)]"
      >
        <div className="mx-auto grid w-full max-w-[1440px] grid-cols-1 items-center gap-8 px-4 py-10 sm:px-8 lg:grid-cols-12 lg:gap-12 lg:px-12 lg:py-10">
          {/* LEFT */}
          <motion.div
            initial={prefersReducedMotion ? false : { y: 10 }}
            animate={{ y: 0 }}
            transition={{ duration: 0.35 }}
            className="min-w-0 lg:col-span-6"
          >
            <div className="inline-flex items-center gap-2 rounded-full border border-[var(--cg-border)] bg-[var(--cg-surface)] px-3.5 py-1.5 text-[11px] font-semibold tracking-wider text-[var(--cg-primary)]">
              <span className="h-1.5 w-1.5 rounded-full bg-[var(--cg-accent)]" />
              CLOUD SECURITY MANAGEMENT
            </div>

            <h1 className="mt-5 font-display text-[32px] font-extrabold leading-[1.1] tracking-tight text-[var(--cg-text)] sm:mt-6 sm:text-5xl lg:text-[54px] lg:leading-[1.08]">
              Cloud security,
              <span className="block text-[var(--cg-primary)]">without the blind spots.</span>
            </h1>

            <p className="mt-4 max-w-xl text-sm leading-relaxed text-[var(--cg-text-muted)] sm:mt-5 sm:text-lg">
              Discover configuration weaknesses, understand security exposure and
              manage remediation from one intelligent workspace.
            </p>

            <div className="mt-7 flex flex-wrap items-center gap-3 sm:mt-8 sm:gap-3.5">
              <Link
                to={consoleTarget}
                className="inline-flex items-center gap-2 rounded-xl bg-[var(--cg-primary)] px-5 py-3 text-sm font-semibold text-[#FFFFFF] shadow-sm hover:bg-[var(--cg-primary-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--cg-primary)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--cg-bg)] transition-colors sm:gap-2.5 sm:px-6 sm:py-3.5"
              >
                <span>Explore CloudGuard Console</span>
                <ArrowRight className="h-4 w-4" />
              </Link>

              <a
                href="#how-it-works"
                className="inline-flex items-center gap-2 rounded-xl border border-[var(--cg-border)] bg-[var(--cg-surface)] px-5 py-3 text-sm font-semibold text-[var(--cg-text)] hover:border-[var(--cg-primary)]/45 hover:bg-[var(--cg-elevated)] transition-colors sm:px-6 sm:py-3.5"
              >
                How It Works
              </a>
            </div>

            <p className="mt-6 flex items-center gap-2 text-xs font-medium text-[var(--cg-text-muted)]">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-[var(--cg-success)]" />
              <span>Local Simulation Environment · No AWS Account Required</span>
            </p>
          </motion.div>

          {/* RIGHT: Genuine React Three Fiber 3D Infrastructure Scene */}
          <motion.div
            initial={prefersReducedMotion ? false : { y: 10 }}
            animate={{ y: 0 }}
            transition={{ duration: 0.4 }}
            className="flex min-w-0 flex-col items-center justify-center lg:col-span-6"
          >
            <Suspense
              fallback={<CloudGuardInfrastructure3D variant="hero" className="w-full" />}
            >
              <CloudGuardScene3D className="w-full" />
            </Suspense>
            <div className="mt-2 flex flex-wrap items-center justify-center gap-6 text-xs font-medium text-[var(--cg-text-muted)]">
              <span className="inline-flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-[var(--cg-primary)]" />
                Compute &amp; Identity Modules
              </span>
              <span className="inline-flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-[var(--cg-accent)]" />
                Continuous Posture Telemetry
              </span>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Capabilities / How It Works Section */}
      <section
        id="capabilities"
        className="w-full border-b border-[var(--cg-border)] bg-[var(--cg-surface)] py-16 transition-colors lg:py-20"
      >
        <div id="how-it-works" className="mx-auto w-full max-w-[1440px] px-5 sm:px-8 lg:px-12">
          <div className="max-w-2xl">
            <span className="text-xs font-semibold uppercase tracking-wider text-[var(--cg-primary)]">
              How CloudGuard Works
            </span>
            <h2 className="mt-2 font-display text-3xl font-bold tracking-tight text-[var(--cg-text)] sm:text-4xl">
              Clarity above complexity
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-[var(--cg-text-muted)] sm:text-base">
              Three focused stages turn raw cloud configuration states into
              auditable security decisions.
            </p>
          </div>

          <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-3">
            {WORKFLOW_STEPS.map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.step}
                  className="flex flex-col justify-between rounded-2xl border border-[var(--cg-border)] bg-[var(--cg-elevated)] p-7 hover:border-[var(--cg-primary)]/40 hover:bg-[var(--cg-surface)] transition-all"
                >
                  <div>
                    <div className="flex items-center justify-between">
                      <div
                        className={`flex h-11 w-11 items-center justify-center rounded-xl ${item.accent}`}
                      >
                        <Icon className="h-5 w-5" />
                      </div>
                      <span className="font-mono text-xs font-semibold text-[var(--cg-text-muted)]">
                        Step {item.step}
                      </span>
                    </div>

                    <h3 className="mt-5 font-display text-lg font-bold text-[var(--cg-text)]">
                      {item.title}
                    </h3>
                    <p className="mt-2.5 text-sm leading-relaxed text-[var(--cg-text-muted)]">
                      {item.description}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Local Simulation Environment Explanation */}
      <section className="w-full bg-[var(--cg-bg)] py-14 transition-colors lg:py-16">
        <div className="mx-auto w-full max-w-[1440px] px-5 sm:px-8 lg:px-12">
          <div className="cg-card grid grid-cols-1 items-center gap-8 rounded-2xl p-6 sm:p-8 lg:grid-cols-12">
            <div className="lg:col-span-8">
              <div className="inline-flex items-center gap-2 text-xs font-semibold text-[var(--cg-text)]">
                <Database className="h-4 w-4 text-[var(--cg-accent)]" />
                Local Simulation Environment
              </div>
              <h2 className="mt-2 font-display text-2xl font-bold text-[var(--cg-text)]">
                Built for safe local evaluation without an AWS account
              </h2>
              <p className="mt-2.5 max-w-3xl text-sm leading-relaxed text-[var(--cg-text-muted)]">
                CloudGuard currently operates against a local SQLite database seeded
                with realistic demonstration cloud resources, findings, scan snapshots,
                and remediation previews. No live AWS credentials are connected or
                required.
              </p>
            </div>

            <div className="flex flex-col gap-3 lg:col-span-4 lg:items-end">
              <Link
                to={consoleTarget}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--cg-primary)] px-6 py-3.5 text-sm font-semibold text-[#FFFFFF] hover:bg-[var(--cg-primary-hover)] transition-colors lg:w-auto"
              >
                <span>Open Security Console</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
              <span className="text-xs text-[var(--cg-text-muted)]">
                Cloud connection status: Not configured
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="w-full border-t border-[var(--cg-border)] bg-[var(--cg-surface)] transition-colors">
        <div className="mx-auto flex w-full max-w-[1440px] flex-col gap-4 px-5 py-7 sm:px-8 lg:flex-row lg:items-center lg:justify-between lg:px-12">
          <div className="flex items-center gap-3">
            <CloudGuardInfrastructure3D variant="mini" size="sm" />
            <div>
              <div className="font-display text-sm font-bold text-[var(--cg-text)]">
                CloudGuard — Intelligent Cloud Security Management System
              </div>
              <div className="text-xs text-[var(--cg-text-muted)]">
                Local Simulation Environment · No real AWS infrastructure connected
              </div>
            </div>
          </div>

          <div className="text-xs text-[var(--cg-text-muted)]">
            © 2026 CloudGuard. All rights reserved.
          </div>
        </div>
      </footer>
    </div>
  );
}
