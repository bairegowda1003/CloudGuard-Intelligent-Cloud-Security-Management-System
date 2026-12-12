import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useTheme } from "@/context/ThemeContext";
import type { DashboardAnalytics } from "@/types/api";

export function DashboardCharts({
  analytics,
}: {
  analytics: DashboardAnalytics;
}) {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === "dark";

  const gridStroke = isDark ? "#293B53" : "#E1E7EF";
  const tickFill = isDark ? "#A5B4C7" : "#64748B";
  const surfaceBg = isDark ? "#152238" : "#FFFFFF";
  const primaryColor = isDark ? "#6685FF" : "#315CF5";
  const accentColor = isDark ? "#35C6D5" : "#20B8C9";
  const successColor = isDark ? "#25B88A" : "#159B79";
  const warningColor = isDark ? "#F2B84B" : "#F0A943";
  const criticalColor = isDark ? "#F16B7A" : "#DC455B";

  const severityColors: Record<string, string> = {
    CRITICAL: criticalColor,
    HIGH: warningColor,
    MEDIUM: primaryColor,
    LOW: accentColor,
  };

  const tooltipStyle = {
    backgroundColor: isDark ? "#1B2B42" : "#FFFFFF",
    border: `1px solid ${gridStroke}`,
    borderRadius: "10px",
    fontSize: "12px",
    color: isDark ? "#F1F5F9" : "#152B46",
    boxShadow: isDark
      ? "0 12px 30px -10px rgba(2, 6, 15, 0.7)"
      : "0 10px 25px -10px rgba(21, 43, 70, 0.18)",
  };

  const activeFindingsCount = analytics.findings_by_severity.reduce(
    (sum, item) => sum + item.count,
    0
  );

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
      {/* 1. Security Posture Trend - Line Chart */}
      <Card className="lg:col-span-5">
        <CardHeader>
          <CardTitle>Security Posture Trend</CardTitle>
          <CardDescription>
            Scan Risk Index (0–100) &amp; findings across historical and engine scans
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={analytics.risk_trend}
                margin={{ top: 10, right: 12, left: -18, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                <XAxis
                  dataKey="date"
                  tick={{ fill: tickFill, fontSize: 11 }}
                  axisLine={{ stroke: gridStroke }}
                />
                <YAxis
                  tick={{ fill: tickFill, fontSize: 11 }}
                  axisLine={{ stroke: gridStroke }}
                />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend
                  verticalAlign="top"
                  height={28}
                  formatter={(value) => (
                    <span className="text-[11px] font-medium text-[var(--cg-text-muted)]">
                      {value}
                    </span>
                  )}
                />
                <Line
                  type="monotone"
                  dataKey="risk_score"
                  name="Scan Risk Index (0–100)"
                  stroke={primaryColor}
                  strokeWidth={2.5}
                  dot={{ r: 4, fill: primaryColor, stroke: surfaceBg, strokeWidth: 2 }}
                  activeDot={{ r: 6, fill: accentColor }}
                />
                <Line
                  type="monotone"
                  dataKey="total_findings"
                  name="Total Findings"
                  stroke={accentColor}
                  strokeWidth={2}
                  strokeDasharray="4 4"
                  dot={{ r: 3.5, fill: accentColor }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>

      {/* 2. Findings by Severity - Donut */}
      <Card className="lg:col-span-3">
        <CardHeader>
          <CardTitle>Findings by Severity</CardTitle>
          <CardDescription>
            {activeFindingsCount} active findings (simulated)
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={analytics.findings_by_severity}
                  dataKey="count"
                  nameKey="severity"
                  cx="50%"
                  cy="45%"
                  innerRadius={48}
                  outerRadius={74}
                  paddingAngle={3}
                  stroke={surfaceBg}
                  strokeWidth={2}
                >
                  {analytics.findings_by_severity.map((entry) => (
                    <Cell
                      key={entry.severity}
                      fill={severityColors[entry.severity] ?? primaryColor}
                    />
                  ))}
                </Pie>
                <Tooltip contentStyle={tooltipStyle} />
                <Legend
                  verticalAlign="bottom"
                  height={32}
                  formatter={(value) => (
                    <span className="text-[11px] font-medium text-[var(--cg-text-muted)]">
                      {value}
                    </span>
                  )}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>

      {/* 3. Resource Distribution - Bar Chart */}
      <Card className="lg:col-span-4">
        <CardHeader>
          <CardTitle>Resource Distribution</CardTitle>
          <CardDescription>
            Compliant vs. misconfigured simulated resources
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={analytics.resource_security_overview}
                margin={{ top: 10, right: 8, left: -20, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                <XAxis
                  dataKey="label"
                  tick={{ fill: tickFill, fontSize: 10 }}
                  interval={0}
                  angle={-14}
                  textAnchor="end"
                  height={42}
                  axisLine={{ stroke: gridStroke }}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fill: tickFill, fontSize: 11 }}
                  axisLine={{ stroke: gridStroke }}
                />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend
                  verticalAlign="top"
                  height={28}
                  formatter={(value) => (
                    <span className="text-[11px] font-medium text-[var(--cg-text-muted)]">
                      {value}
                    </span>
                  )}
                />
                <Bar
                  dataKey="secure"
                  name="Secure"
                  stackId="a"
                  fill={successColor}
                  radius={[0, 0, 0, 0]}
                />
                <Bar
                  dataKey="at_risk"
                  name="Misconfigured"
                  stackId="a"
                  fill={criticalColor}
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
