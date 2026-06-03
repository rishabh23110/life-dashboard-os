import { useQuery } from "@tanstack/react-query";
import { Zap, BookOpen, Heart, DollarSign, Target, Flame, AlertTriangle, TrendingUp } from "lucide-react";
import { motion } from "framer-motion";
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer,
  AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid,
} from "recharts";
import ScoreCard from "@/components/dashboard/ScoreCard";
import InsightCard from "@/components/dashboard/InsightCard";
import { ScoreCardSkeleton, InsightSkeleton } from "@/components/common/SkeletonCard";
import { dashboardApi } from "@/lib/api";
import type { DashboardOverview, ScoreSnapshot } from "@/types";
import { formatDate, scoreToColor, cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";

const INTEGRATION_ICONS: Record<string, string> = {
  google: "📅",
  github: "💻",
  leetcode: "🧩",
};

export default function Overview() {
  const { data: overview, isLoading: overviewLoading } = useQuery<DashboardOverview>({
    queryKey: ["overview"],
    queryFn: () => dashboardApi.overview().then((r) => r.data),
    staleTime: 5 * 60 * 1000,
  });

  const { data: scores } = useQuery<ScoreSnapshot[]>({
    queryKey: ["scores", "weekly"],
    queryFn: () => dashboardApi.scores("weekly", 8).then((r) => r.data),
    staleTime: 5 * 60 * 1000,
  });

  const cs = overview?.current_scores;
  const ps = overview?.prev_scores;

  const radarData = cs
    ? [
        { subject: "Productivity", value: cs.productivity_score, fullMark: 100 },
        { subject: "Focus", value: cs.focus_score, fullMark: 100 },
        { subject: "Learning", value: cs.learning_score, fullMark: 100 },
        { subject: "Health", value: cs.health_score, fullMark: 100 },
        { subject: "Finance", value: cs.financial_health_score, fullMark: 100 },
      ]
    : [];

  const trendData = scores
    ?.slice()
    .reverse()
    .map((s) => ({
      week: formatDate(s.period_start),
      overall: s.overall_life_score,
      productivity: s.productivity_score,
      health: s.health_score,
    })) ?? [];

  return (
    <div className="p-6 space-y-6 max-w-7xl">
      {/* Top stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
        {/* Overall Life Score */}
        <motion.div
          initial={{ opacity: 0, scale: 0.96 }}
          animate={{ opacity: 1, scale: 1 }}
          className="xl:col-span-1 bg-gradient-to-br from-brand-500 to-purple-600 rounded-xl p-5 text-white"
        >
          <div className="flex items-start justify-between">
            <div>
              <p className="text-sm font-medium text-white/70">Overall Life Score</p>
              <p className="text-5xl font-black mt-1">
                {cs ? Math.round(cs.overall_life_score) : "—"}
              </p>
              <p className="text-sm text-white/70 mt-1">/100</p>
            </div>
            <div className="text-right">
              <TrendingUp className="w-8 h-8 text-white/60 ml-auto" />
              {overview?.streak_days ? (
                <div className="flex items-center gap-1 mt-2 text-white/90">
                  <Flame className="w-4 h-4 text-orange-300" />
                  <span className="text-sm font-semibold">{overview.streak_days} day streak</span>
                </div>
              ) : null}
            </div>
          </div>
          {overview?.connected_integrations && (
            <div className="flex items-center gap-2 mt-4">
              {overview.connected_integrations.map((p) => (
                <span key={p} className="text-lg" title={p}>{INTEGRATION_ICONS[p] ?? "🔗"}</span>
              ))}
              {overview.connected_integrations.length === 0 && (
                <span className="text-xs text-white/60">No integrations connected</span>
              )}
            </div>
          )}
        </motion.div>

        {/* Burnout status */}
        {cs && (
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.05 }}
            className={cn(
              "rounded-xl p-5 border",
              cs.burnout_risk_level === "low" && "bg-green-500/10 border-green-500/20",
              cs.burnout_risk_level === "moderate" && "bg-amber-500/10 border-amber-500/20",
              cs.burnout_risk_level === "high" && "bg-red-500/10 border-red-500/20",
              cs.burnout_risk_level === "critical" && "bg-red-700/10 border-red-700/30",
            )}
          >
            <div className="flex items-start gap-3">
              <AlertTriangle className={cn(
                "w-6 h-6 mt-0.5",
                cs.burnout_risk_level === "low" && "text-green-500",
                cs.burnout_risk_level === "moderate" && "text-amber-500",
                (cs.burnout_risk_level === "high" || cs.burnout_risk_level === "critical") && "text-red-500",
              )} />
              <div>
                <p className="font-semibold">Burnout Risk</p>
                <Badge className={cn("mt-1 uppercase text-xs",
                  cs.burnout_risk_level === "low" && "bg-green-500",
                  cs.burnout_risk_level === "moderate" && "bg-amber-500",
                  (cs.burnout_risk_level === "high" || cs.burnout_risk_level === "critical") && "bg-red-500",
                )}>
                  {cs.burnout_risk_level}
                </Badge>
                <p className="text-sm text-muted-foreground mt-2">
                  Risk score: {Math.round(cs.burnout_risk_score)}/100
                </p>
              </div>
            </div>
          </motion.div>
        )}
      </div>

      {/* Score cards grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 xl:grid-cols-5 gap-4">
        {overviewLoading
          ? Array.from({ length: 5 }).map((_, i) => <ScoreCardSkeleton key={i} />)
          : cs
          ? [
              { title: "Productivity", score: cs.productivity_score, prev: ps?.productivity_score, icon: Zap, desc: "Deep work & focus" },
              { title: "Focus", score: cs.focus_score, prev: ps?.focus_score, icon: Target, desc: "Quality focus blocks" },
              { title: "Learning", score: cs.learning_score, prev: ps?.learning_score, icon: BookOpen, desc: "Coding & LeetCode" },
              { title: "Health", score: cs.health_score, prev: ps?.health_score, icon: Heart, desc: "Sleep, steps & workouts" },
              { title: "Finance", score: cs.financial_health_score, prev: ps?.financial_health_score, icon: DollarSign, desc: "Spending & savings" },
            ].map((card, i) => (
              <ScoreCard
                key={card.title}
                title={card.title}
                score={card.score}
                prevScore={card.prev}
                icon={card.icon}
                description={card.desc}
                index={i}
              />
            ))
          : Array.from({ length: 5 }).map((_, i) => <ScoreCardSkeleton key={i} />)}
      </div>

      {/* Charts & Insight row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Trend chart */}
        <div className="lg:col-span-2 bg-card border border-border rounded-xl p-5">
          <h3 className="text-sm font-semibold mb-4">Overall Score Trend</h3>
          {trendData.length > 0 ? (
            <ResponsiveContainer width="100%" height={240}>
              <AreaChart data={trendData}>
                <defs>
                  <linearGradient id="overall" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis dataKey="week" tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{ backgroundColor: "hsl(var(--card))", border: "1px solid hsl(var(--border))", borderRadius: 8 }}
                  labelStyle={{ color: "hsl(var(--foreground))" }}
                />
                <Area type="monotone" dataKey="overall" stroke="#6366f1" fill="url(#overall)" strokeWidth={2} dot={false} name="Overall" />
                <Area type="monotone" dataKey="productivity" stroke="#22c55e" fill="none" strokeWidth={1.5} strokeDasharray="4 2" dot={false} name="Productivity" />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-60 text-muted-foreground text-sm">
              Not enough data yet. Connect integrations to get started.
            </div>
          )}
        </div>

        {/* Radar chart */}
        <div className="bg-card border border-border rounded-xl p-5">
          <h3 className="text-sm font-semibold mb-4">Life Balance Radar</h3>
          {radarData.length > 0 ? (
            <ResponsiveContainer width="100%" height={240}>
              <RadarChart data={radarData}>
                <PolarGrid stroke="hsl(var(--border))" />
                <PolarAngleAxis dataKey="subject" tick={{ fontSize: 11 }} />
                <Radar name="You" dataKey="value" stroke="#6366f1" fill="#6366f1" fillOpacity={0.3} />
              </RadarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-60 text-muted-foreground text-sm">
              Log data to see your balance.
            </div>
          )}
        </div>
      </div>

      {/* Latest insight */}
      {overviewLoading ? (
        <InsightSkeleton />
      ) : overview?.latest_insight ? (
        <InsightCard insight={overview.latest_insight} />
      ) : null}
    </div>
  );
}
