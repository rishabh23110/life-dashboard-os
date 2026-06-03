import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { AlertTriangle, TrendingUp, Moon, Coffee, Calendar, Activity } from "lucide-react";
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer, ReferenceLine,
} from "recharts";
import { dashboardApi } from "@/lib/api";
import type { ScoreSnapshot } from "@/types";
import { formatDate, cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";

const BURNOUT_CONFIG = {
  low: { color: "#22c55e", bg: "bg-green-500/10", border: "border-green-500/30", label: "You're in great shape. Keep maintaining your current balance." },
  moderate: { color: "#f59e0b", bg: "bg-amber-500/10", border: "border-amber-500/30", label: "Watch your workload. Schedule rest days and protect sleep time." },
  high: { color: "#ef4444", bg: "bg-red-500/10", border: "border-red-500/30", label: "High burnout risk detected. Take immediate steps to reduce workload." },
  critical: { color: "#dc2626", bg: "bg-red-700/10", border: "border-red-700/30", label: "Critical burnout risk! You need a significant break now." },
};

export default function Burnout() {
  const { data: scores } = useQuery<ScoreSnapshot[]>({
    queryKey: ["scores", "weekly"],
    queryFn: () => dashboardApi.scores("weekly", 12).then((r) => r.data),
  });

  const { data: fitness } = useQuery({
    queryKey: ["fitness-metrics"],
    queryFn: () => dashboardApi.fitnessMetrics().then((r) => r.data),
  });

  const latest = scores?.[0];
  const level = (latest?.burnout_risk_level ?? "low") as keyof typeof BURNOUT_CONFIG;
  const config = BURNOUT_CONFIG[level];

  const trendData = scores
    ?.slice()
    .reverse()
    .map((s) => ({
      week: formatDate(s.period_start),
      burnout: s.burnout_risk_score,
      productivity: s.productivity_score,
      health: s.health_score,
    })) ?? [];

  const riskIndicators = [
    {
      label: "Sleep Deprivation",
      value: fitness ? (fitness as any).avg_sleep_hours < 6.5 ? "Yes" : "No" : "—",
      risk: fitness ? (fitness as any).avg_sleep_hours < 6.5 : false,
      icon: Moon,
    },
    {
      label: "Avg Sleep",
      value: fitness ? `${(fitness as any).avg_sleep_hours}h` : "—",
      risk: fitness ? (fitness as any).avg_sleep_hours < 7 : false,
      icon: Moon,
    },
    {
      label: "Workout Days",
      value: fitness ? (fitness as any).workout_days : "—",
      risk: fitness ? (fitness as any).workout_days < 3 : false,
      icon: Activity,
    },
    {
      label: "Recovery Score",
      value: fitness ? `${Math.round((fitness as any).recovery_score)}/100` : "—",
      risk: fitness ? (fitness as any).recovery_score < 40 : false,
      icon: TrendingUp,
    },
  ];

  return (
    <div className="p-6 space-y-6 max-w-7xl">
      {/* Current status banner */}
      {latest && (
        <motion.div
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          className={cn("rounded-xl border p-6", config.bg, config.border)}
        >
          <div className="flex items-start gap-4">
            <AlertTriangle className="w-8 h-8 mt-0.5 shrink-0" style={{ color: config.color }} />
            <div className="flex-1">
              <div className="flex items-center gap-3 mb-2">
                <h2 className="text-xl font-bold">Burnout Risk Assessment</h2>
                <Badge className="uppercase text-xs font-bold" style={{ backgroundColor: config.color }}>
                  {level}
                </Badge>
              </div>
              <div className="flex items-baseline gap-2 mb-3">
                <span className="text-4xl font-black" style={{ color: config.color }}>
                  {Math.round(latest.burnout_risk_score)}
                </span>
                <span className="text-muted-foreground">/100 risk score</span>
              </div>
              <p className="text-muted-foreground">{config.label}</p>
            </div>
          </div>
        </motion.div>
      )}

      {/* Risk indicators */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {riskIndicators.map(({ label, value, risk, icon: Icon }, i) => (
          <motion.div
            key={label}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05 }}
            className={cn(
              "bg-card border rounded-xl p-4 flex items-center gap-3",
              risk ? "border-red-500/30" : "border-border"
            )}
          >
            <div className={cn("w-9 h-9 rounded-lg flex items-center justify-center", risk ? "bg-red-500/10" : "bg-muted")}>
              <Icon className={cn("w-4 h-4", risk ? "text-red-500" : "text-muted-foreground")} />
            </div>
            <div>
              <p className={cn("text-lg font-bold", risk ? "text-red-500" : "")}>{value}</p>
              <p className="text-xs text-muted-foreground">{label}</p>
            </div>
          </motion.div>
        ))}
      </div>

      {/* Burnout trend */}
      <div className="bg-card border border-border rounded-xl p-5">
        <h3 className="text-sm font-semibold mb-4">Burnout Risk Trend (12 weeks)</h3>
        {trendData.length > 0 ? (
          <ResponsiveContainer width="100%" height={280}>
            <AreaChart data={trendData}>
              <defs>
                <linearGradient id="burnoutGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
              <XAxis dataKey="week" tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={{ backgroundColor: "hsl(var(--card))", border: "1px solid hsl(var(--border))", borderRadius: 8 }} />
              <ReferenceLine y={25} stroke="#22c55e" strokeDasharray="4 2" label={{ value: "Low", fill: "#22c55e", fontSize: 11 }} />
              <ReferenceLine y={50} stroke="#f59e0b" strokeDasharray="4 2" label={{ value: "Moderate", fill: "#f59e0b", fontSize: 11 }} />
              <ReferenceLine y={75} stroke="#ef4444" strokeDasharray="4 2" label={{ value: "High", fill: "#ef4444", fontSize: 11 }} />
              <Area type="monotone" dataKey="burnout" stroke="#ef4444" fill="url(#burnoutGrad)" strokeWidth={2} dot={false} name="Burnout Risk" />
              <Area type="monotone" dataKey="health" stroke="#22c55e" fill="none" strokeWidth={1.5} strokeDasharray="4 2" dot={false} name="Health Score" />
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <div className="flex items-center justify-center h-60 text-muted-foreground text-sm">
            Not enough data yet. Keep logging activity.
          </div>
        )}
      </div>

      {/* Recovery recommendations */}
      <div className="bg-card border border-border rounded-xl p-5">
        <h3 className="text-sm font-semibold mb-4">Recovery Recommendations</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[
            { icon: Moon, title: "Protect Sleep", desc: "Aim for 7-9 hours. Set a consistent bedtime and avoid screens 1h before bed." },
            { icon: Calendar, title: "Schedule Rest Days", desc: "Block at least 1-2 days per week with no deep work or meetings." },
            { icon: Coffee, title: "Micro-Breaks", desc: "Take a 10-minute break every 90 minutes of focused work." },
          ].map(({ icon: Icon, title, desc }) => (
            <div key={title} className="bg-muted/30 rounded-lg p-4">
              <Icon className="w-5 h-5 text-brand-500 mb-2" />
              <h4 className="font-medium text-sm mb-1">{title}</h4>
              <p className="text-xs text-muted-foreground">{desc}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
