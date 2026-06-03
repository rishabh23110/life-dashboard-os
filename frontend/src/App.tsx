import { BrowserRouter, Routes, Route, Navigate, Outlet, useLocation } from "react-router-dom";
import { QueryClient, QueryClientProvider, useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer, Cell,
} from "recharts";
import { useAuthStore } from "@/stores/authStore";
import { useDashboardStore } from "@/stores/dashboardStore";
import Sidebar from "@/components/layout/Sidebar";
import Header from "@/components/layout/Header";
import Login from "@/pages/auth/Login";
import Register from "@/pages/auth/Register";
import Onboarding from "@/pages/onboarding";
import Overview from "@/pages/dashboard/Overview";
import Productivity from "@/pages/dashboard/Productivity";
import Finance from "@/pages/dashboard/Finance";
import Burnout from "@/pages/dashboard/Burnout";
import Coach from "@/pages/dashboard/Coach";
import { dashboardApi, reportsApi, integrationsApi } from "@/lib/api";
import { downloadBlob } from "@/lib/utils";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

function ProtectedRoute({ requireOnboarding = false }: { requireOnboarding?: boolean }) {
  const { isAuthenticated, user } = useAuthStore();
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  if (requireOnboarding && !user?.onboarding_completed) return <Navigate to="/onboarding" replace />;
  return <Outlet />;
}

const PAGE_TITLES: Record<string, string> = {
  "/dashboard": "Overview",
  "/dashboard/productivity": "Productivity",
  "/dashboard/learning": "Learning",
  "/dashboard/finance": "Finance",
  "/dashboard/fitness": "Fitness",
  "/dashboard/burnout": "Burnout Risk",
  "/dashboard/coach": "AI Coach",
  "/dashboard/reports": "Reports",
  "/dashboard/settings": "Settings",
};

function DashboardLayout() {
  const { theme } = useDashboardStore();
  const location = useLocation();
  const title = PAGE_TITLES[location.pathname] ?? "Dashboard";

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
  }, [theme]);

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      <Sidebar />
      <div className="flex-1 flex flex-col overflow-hidden">
        <Header title={title} />
        <main className="flex-1 overflow-y-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default function App() {
  const { theme } = useDashboardStore();

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          {/* Public */}
          <Route path="/" element={<Navigate to="/login" replace />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          {/* Protected — onboarding */}
          <Route element={<ProtectedRoute />}>
            <Route path="/onboarding" element={<Onboarding />} />
          </Route>

          {/* Protected — dashboard */}
          <Route element={<ProtectedRoute requireOnboarding />}>
            <Route element={<DashboardLayout />}>
              <Route path="/dashboard" element={<Overview />} />
              <Route path="/dashboard/productivity" element={<Productivity />} />
              <Route path="/dashboard/learning" element={<LearningPage />} />
              <Route path="/dashboard/finance" element={<Finance />} />
              <Route path="/dashboard/fitness" element={<FitnessPage />} />
              <Route path="/dashboard/burnout" element={<Burnout />} />
              <Route path="/dashboard/coach" element={<Coach />} />
              <Route path="/dashboard/reports" element={<ReportsPage />} />
              <Route path="/dashboard/settings" element={<SettingsPage />} />
            </Route>
          </Route>

          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

// ─────────────────────────────────────────────────────────
// Inline lightweight pages
// ─────────────────────────────────────────────────────────

function LearningPage() {
  const { data: lc } = useQuery({
    queryKey: ["leetcode-metrics"],
    queryFn: () => dashboardApi.leetcodeMetrics().then((r) => r.data as {
      total_solved: number; easy_solved: number; medium_solved: number;
      hard_solved: number; current_streak: number; acceptance_rate: number | null; contest_count: number;
    }),
  });

  const diffData = lc ? [
    { name: "Easy",   count: lc.easy_solved,   fill: "#22c55e" },
    { name: "Medium", count: lc.medium_solved,  fill: "#f59e0b" },
    { name: "Hard",   count: lc.hard_solved,    fill: "#ef4444" },
  ] : [];

  return (
    <div className="p-6 space-y-6 max-w-5xl">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Total Solved",     value: lc?.total_solved ?? "—" },
          { label: "Current Streak",   value: lc ? `${lc.current_streak}d` : "—" },
          { label: "Acceptance Rate",  value: lc?.acceptance_rate ? `${lc.acceptance_rate}%` : "—" },
          { label: "Contests",         value: lc?.contest_count ?? "—" },
        ].map(({ label, value }) => (
          <div key={label} className="bg-card border border-border rounded-xl p-4">
            <p className="text-2xl font-bold">{value}</p>
            <p className="text-xs text-muted-foreground">{label}</p>
          </div>
        ))}
      </div>
      <div className="bg-card border border-border rounded-xl p-5">
        <h3 className="text-sm font-semibold mb-4">Problems by Difficulty</h3>
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={diffData}>
            <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
            <XAxis dataKey="name" tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
            <YAxis tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
            <Tooltip
              contentStyle={{ backgroundColor: "hsl(var(--card))", border: "1px solid hsl(var(--border))", borderRadius: 8 }}
            />
            <Bar dataKey="count" radius={[4, 4, 0, 0]}>
              {diffData.map((entry, i) => (
                <Cell key={i} fill={entry.fill} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

function FitnessPage() {
  const { data: fitness } = useQuery({
    queryKey: ["fitness-metrics"],
    queryFn: () => dashboardApi.fitnessMetrics().then((r) => r.data as {
      avg_steps: number; avg_sleep_hours: number; workout_days: number; recovery_score: number;
    }),
  });

  return (
    <div className="p-6 space-y-6 max-w-5xl">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Avg Steps",      value: fitness ? Math.round(fitness.avg_steps).toLocaleString() : "—" },
          { label: "Avg Sleep",      value: fitness ? `${fitness.avg_sleep_hours}h` : "—" },
          { label: "Workout Days",   value: fitness?.workout_days ?? "—" },
          { label: "Recovery Score", value: fitness ? `${Math.round(fitness.recovery_score)}/100` : "—" },
        ].map(({ label, value }) => (
          <div key={label} className="bg-card border border-border rounded-xl p-4">
            <p className="text-2xl font-bold">{value}</p>
            <p className="text-xs text-muted-foreground">{label}</p>
          </div>
        ))}
      </div>
      <div className="bg-card border border-border rounded-xl p-6 text-center text-muted-foreground text-sm">
        Connect a fitness tracker or log data manually to see detailed charts.
      </div>
    </div>
  );
}

function ReportsPage() {
  const qc = useQueryClient();

  const { data: reports } = useQuery({
    queryKey: ["reports"],
    queryFn: () => reportsApi.list().then((r) => r.data as Array<{
      id: string; report_type: string; period_start: string; period_end: string; status: string;
    }>),
  });

  const generateMutation = useMutation({
    mutationFn: (type: string) => reportsApi.generate(type),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["reports"] }),
  });

  return (
    <div className="p-6 space-y-6 max-w-3xl">
      <div className="flex gap-3">
        <button
          onClick={() => generateMutation.mutate("weekly")}
          className="bg-primary text-primary-foreground rounded-lg px-4 py-2 text-sm font-medium hover:bg-primary/90 transition-colors"
        >
          Generate Weekly Report
        </button>
        <button
          onClick={() => generateMutation.mutate("monthly")}
          className="bg-secondary text-secondary-foreground rounded-lg px-4 py-2 text-sm font-medium hover:bg-secondary/80 transition-colors"
        >
          Generate Monthly Report
        </button>
      </div>
      <div className="space-y-3">
        {(reports ?? []).map((r) => (
          <div key={r.id} className="bg-card border border-border rounded-xl p-4 flex items-center justify-between">
            <div>
              <p className="font-medium capitalize">{r.report_type} Report</p>
              <p className="text-xs text-muted-foreground">{r.period_start} → {r.period_end}</p>
            </div>
            <div className="flex items-center gap-3">
              <span className={`text-xs px-2 py-1 rounded-full ${r.status === "ready" ? "bg-green-500/10 text-green-500" : "bg-muted text-muted-foreground"}`}>
                {r.status}
              </span>
              {r.status === "ready" && (
                <button
                  onClick={() =>
                    reportsApi.download(r.id).then((res) => downloadBlob(res.data as Blob, `report_${r.id}.pdf`))
                  }
                  className="text-xs text-primary hover:underline"
                >
                  Download PDF
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function SettingsPage() {
  const { user } = useAuthStore();

  const { data: integrations } = useQuery({
    queryKey: ["integrations"],
    queryFn: () => integrationsApi.status().then((r) => r.data as Record<string, { connected: boolean }>),
  });

  return (
    <div className="p-6 space-y-6 max-w-2xl">
      <div className="bg-card border border-border rounded-xl p-5">
        <h3 className="font-semibold mb-4">Profile</h3>
        <div className="space-y-2 text-sm">
          <div className="flex justify-between"><span className="text-muted-foreground">Name</span><span>{user?.full_name}</span></div>
          <div className="flex justify-between"><span className="text-muted-foreground">Email</span><span>{user?.email}</span></div>
          <div className="flex justify-between"><span className="text-muted-foreground">Username</span><span>@{user?.username}</span></div>
          <div className="flex justify-between"><span className="text-muted-foreground">Timezone</span><span>{user?.timezone}</span></div>
        </div>
      </div>
      <div className="bg-card border border-border rounded-xl p-5">
        <h3 className="font-semibold mb-4">Integrations</h3>
        <div className="space-y-3">
          {["google", "github"].map((p) => (
            <div key={p} className="flex items-center justify-between">
              <span className="capitalize text-sm">{p}</span>
              <span className={`text-xs px-2 py-1 rounded-full ${integrations?.[p]?.connected ? "bg-green-500/10 text-green-500" : "bg-muted text-muted-foreground"}`}>
                {integrations?.[p]?.connected ? "Connected" : "Not connected"}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
