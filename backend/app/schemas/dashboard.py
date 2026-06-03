import uuid
from datetime import date, datetime
from typing import Any
from pydantic import BaseModel
from app.models.scores import ScorePeriod, BurnoutRisk


class ScoreSnapshot(BaseModel):
    productivity_score: float
    focus_score: float
    learning_score: float
    health_score: float
    financial_health_score: float
    burnout_risk_score: float
    overall_life_score: float
    burnout_risk_level: BurnoutRisk
    period_start: date
    period_end: date
    metrics: dict[str, Any] | None = None

    model_config = {"from_attributes": True}


class InsightResponse(BaseModel):
    id: uuid.UUID
    period: ScorePeriod
    period_start: date
    title: str
    summary: str
    recommendations: list[str] | None = None
    highlights: list[str] | None = None
    warnings: list[str] | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DashboardOverview(BaseModel):
    current_scores: ScoreSnapshot | None
    prev_scores: ScoreSnapshot | None
    latest_insight: InsightResponse | None
    streak_days: int
    connected_integrations: list[str]


class CalendarMetrics(BaseModel):
    total_events: int
    meeting_hours: float
    deep_work_hours: float
    study_hours: float
    free_time_hours: float
    context_switches: int
    calendar_utilization_pct: float


class GitHubMetrics(BaseModel):
    total_commits: int
    total_prs: int
    coding_hours_estimate: float
    active_days: int
    current_streak: int
    longest_streak: int
    top_languages: dict[str, int]


class LeetCodeMetrics(BaseModel):
    total_solved: int
    easy_solved: int
    medium_solved: int
    hard_solved: int
    acceptance_rate: float | None
    current_streak: int
    recent_solved_per_day: float
    contest_count: int


class FinanceMetrics(BaseModel):
    total_spent: float
    total_income: float | None
    savings_rate: float
    by_category: dict[str, float]
    largest_category: str
    subscription_total: float
    month_over_month_change_pct: float


class FitnessMetrics(BaseModel):
    avg_steps: float
    avg_sleep_hours: float
    avg_calories_burned: float
    workout_days: int
    avg_workout_duration: float
    sleep_quality_avg: float | None
    recovery_score: float


class ExpenseCreate(BaseModel):
    amount: float
    currency: str = "USD"
    category: str
    description: str | None = None
    transaction_date: date
    is_recurring: bool = False


class FitnessCreate(BaseModel):
    record_date: date
    steps: int | None = None
    calories_burned: float | None = None
    active_minutes: int | None = None
    workout_duration_minutes: int | None = None
    workout_type: str | None = None
    sleep_hours: float | None = None
    sleep_quality: int | None = None
    resting_heart_rate: int | None = None
    weight_kg: float | None = None


class OnboardingData(BaseModel):
    github_username: str | None = None
    leetcode_username: str | None = None
    timezone: str = "UTC"
