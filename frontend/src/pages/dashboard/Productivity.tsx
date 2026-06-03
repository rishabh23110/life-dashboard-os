import { useQuery } from "@tanstack/react-query";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer,
  LineChart, Line, Legend,
} from "recharts";
import { motion } from "framer-motion";
import { Zap, Clock, Coffee, GitCommit, Code } from "lucide-react";
import { dashboardApi } from "@/lib/api";
import type { GitHubMetrics } from "@/types";
import { ChartSkeleton } from "@/components/common/SkeletonCard";

function StatBlock({ label, value, icon: Icon, color }: { label: string; value: string | number; icon: any; color: string }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-card border border-border rounded-xl p-4 flex items-center gap-4"
    >
      <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ background: `${color}20` }}>
        <Icon className="w-5 h-5" style={{ color }} />
      </div>
      <div>
        <p className="text-2xl font-bold">{value}</p>
        <p className="text-xs text-muted-foreground">{label}</p>
      </div>
    </motion.div>
  );
}

export default function Productivity() {
  const { data: github, isLoading } = useQuery<GitHubMetrics>({
    queryKey: ["github-metrics"],
    queryFn: () => dashboardApi.githubMetrics().then((r) => r.data),
  });

  const { data: calendar } = useQuery({
    queryKey: ["calendar-metrics"],
    queryFn: () => dashboardApi.calendarMetrics().then((r) => r.data),
  });

  const langData = github
    ? Object.entries(github.top_languages)
        .map(([name, count]) => ({ name, count }))
        .sort((a, b) => b.count - a.count)
    : [];

  return (
    <div className="p-6 space-y-6 max-w-7xl">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatBlock label="Total Commits (30d)" value={github?.total_commits ?? "—"} icon={GitCommit} color="#6366f1" />
        <StatBlock label="Coding Hours" value={github ? `${github.coding_hours_estimate}h` : "—"} icon={Code} color="#22c55e" />
        <StatBlock label="Current Streak" value={github ? `${github.current_streak}d` : "—"} icon={Zap} color="#f59e0b" />
        <StatBlock label="Deep Work Hours" value={calendar ? `${(calendar as any).deep_work_hours}h` : "—"} icon={Clock} color="#8b5cf6" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {isLoading ? (
          <>
            <ChartSkeleton height={260} />
            <ChartSkeleton height={260} />
          </>
        ) : (
          <>
            {/* Language breakdown */}
            <div className="bg-card border border-border rounded-xl p-5">
              <h3 className="text-sm font-semibold mb-4">Top Languages</h3>
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={langData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="hsl(var(--border))" />
                  <XAxis type="number" tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
                  <YAxis dataKey="name" type="category" tick={{ fontSize: 11 }} tickLine={false} axisLine={false} width={80} />
                  <Tooltip contentStyle={{ backgroundColor: "hsl(var(--card))", border: "1px solid hsl(var(--border))", borderRadius: 8 }} />
                  <Bar dataKey="count" fill="#6366f1" radius={[0, 4, 4, 0]} name="Lines" />
                </BarChart>
              </ResponsiveContainer>
            </div>

            {/* Time breakdown */}
            <div className="bg-card border border-border rounded-xl p-5">
              <h3 className="text-sm font-semibold mb-4">Calendar Time Breakdown</h3>
              {calendar ? (
                <div className="space-y-4 mt-6">
                  {[
                    { label: "Deep Work", hours: (calendar as any).deep_work_hours, color: "#6366f1" },
                    { label: "Meetings", hours: (calendar as any).meeting_hours, color: "#ef4444" },
                    { label: "Study", hours: (calendar as any).study_hours, color: "#22c55e" },
                    { label: "Free Time", hours: (calendar as any).free_time_hours, color: "#94a3b8" },
                  ].map(({ label, hours, color }) => {
                    const total = (calendar as any).deep_work_hours + (calendar as any).meeting_hours + (calendar as any).study_hours;
                    const pct = total > 0 ? (hours / total) * 100 : 0;
                    return (
                      <div key={label} className="space-y-1">
                        <div className="flex justify-between text-sm">
                          <span className="text-muted-foreground">{label}</span>
                          <span className="font-medium">{hours}h</span>
                        </div>
                        <div className="h-2 bg-muted rounded-full overflow-hidden">
                          <motion.div
                            className="h-full rounded-full"
                            style={{ backgroundColor: color }}
                            initial={{ width: 0 }}
                            animate={{ width: `${pct}%` }}
                            transition={{ duration: 0.8 }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="flex items-center justify-center h-60 text-muted-foreground text-sm">
                  Connect Google Calendar to see time breakdown.
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
