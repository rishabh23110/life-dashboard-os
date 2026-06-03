export interface User {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: "user" | "admin";
  is_verified: boolean;
  avatar_url: string | null;
  timezone: string;
  onboarding_completed: boolean;
  created_at: string;
}

export interface ScoreSnapshot {
  productivity_score: number;
  focus_score: number;
  learning_score: number;
  health_score: number;
  financial_health_score: number;
  burnout_risk_score: number;
  overall_life_score: number;
  burnout_risk_level: "low" | "moderate" | "high" | "critical";
  period_start: string;
  period_end: string;
  metrics: Record<string, unknown> | null;
}

export interface InsightResponse {
  id: string;
  period: "daily" | "weekly" | "monthly";
  period_start: string;
  title: string;
  summary: string;
  recommendations: string[] | null;
  highlights: string[] | null;
  warnings: string[] | null;
  created_at: string;
}

export interface DashboardOverview {
  current_scores: ScoreSnapshot | null;
  prev_scores: ScoreSnapshot | null;
  latest_insight: InsightResponse | null;
  streak_days: number;
  connected_integrations: string[];
}

export interface GitHubMetrics {
  total_commits: number;
  total_prs: number;
  coding_hours_estimate: number;
  active_days: number;
  current_streak: number;
  longest_streak: number;
  top_languages: Record<string, number>;
}

export interface LeetCodeMetrics {
  total_solved: number;
  easy_solved: number;
  medium_solved: number;
  hard_solved: number;
  acceptance_rate: number | null;
  current_streak: number;
  recent_solved_per_day: number;
  contest_count: number;
}

export interface FinanceMetrics {
  total_spent: number;
  total_income: number | null;
  savings_rate: number;
  by_category: Record<string, number>;
  largest_category: string;
  subscription_total: number;
  month_over_month_change_pct: number;
}

export interface FitnessMetrics {
  avg_steps: number;
  avg_sleep_hours: number;
  avg_calories_burned: number;
  workout_days: number;
  avg_workout_duration: number;
  sleep_quality_avg: number | null;
  recovery_score: number;
}

export interface IntegrationStatus {
  [provider: string]: {
    connected: boolean;
    status: string;
    updated_at: string;
  };
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface Report {
  id: string;
  report_type: string;
  period_start: string;
  period_end: string;
  status: "pending" | "generating" | "ready" | "failed";
  created_at: string;
}

export type BurnoutLevel = "low" | "moderate" | "high" | "critical";

export const BURNOUT_COLORS: Record<BurnoutLevel, string> = {
  low: "#22c55e",
  moderate: "#f59e0b",
  high: "#ef4444",
  critical: "#dc2626",
};

export const SCORE_COLOR = (score: number): string => {
  if (score >= 80) return "#22c55e";
  if (score >= 60) return "#3b82f6";
  if (score >= 40) return "#f59e0b";
  return "#ef4444";
};
