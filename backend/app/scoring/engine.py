"""
Weighted scoring engine for Life Dashboard OS.

All scores are normalized to 0-100. Weights are configurable via the
SCORING_CONFIG dict so the formula can evolve without code changes.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

SCORING_CONFIG = {
    "productivity": {
        "deep_work_hours_target": 4.0,        # ideal deep work hours/day
        "meeting_ratio_max": 0.40,             # meetings / total hours ceiling
        "context_switch_penalty": 2,           # pts lost per switch over 4
        "weights": {"deep_work": 0.50, "meeting_ratio": 0.25, "context_switches": 0.25},
    },
    "focus": {
        "avg_block_target_mins": 90,           # ideal focus block length
        "weights": {"block_length": 0.60, "deep_work_ratio": 0.40},
    },
    "learning": {
        "target_commits_week": 10,
        "target_lc_problems_week": 5,
        "weights": {"github": 0.50, "leetcode": 0.50},
    },
    "health": {
        "sleep_target": 8.0,
        "steps_target": 10000,
        "workout_days_target": 4,
        "weights": {"sleep": 0.40, "steps": 0.30, "workouts": 0.30},
    },
    "financial": {
        "savings_rate_target": 0.20,           # 20% savings rate
        "weights": {"savings_rate": 0.60, "spending_stability": 0.40},
    },
    "burnout": {
        "overwork_hours_threshold": 55,        # weekly hours
        "sleep_deprivation_threshold": 6.0,
        "no_rest_day_threshold": 7,
    },
    "overall": {
        "weights": {
            "productivity": 0.25,
            "learning": 0.20,
            "health": 0.25,
            "financial": 0.15,
            "focus": 0.15,
        }
    },
}


@dataclass
class WeeklyData:
    """Aggregated weekly metrics passed into the scoring engine."""
    # Calendar
    deep_work_hours: float = 0.0
    meeting_hours: float = 0.0
    study_hours: float = 0.0
    total_calendar_hours: float = 0.0
    context_switches: int = 0
    avg_focus_block_mins: float = 0.0
    days_with_calendar: int = 0

    # GitHub
    commits: int = 0
    coding_hours: float = 0.0
    github_active_days: int = 0

    # LeetCode
    lc_problems_solved: int = 0
    lc_hard_solved: int = 0
    lc_streak: int = 0

    # Fitness
    avg_sleep_hours: float = 0.0
    avg_steps: float = 0.0
    workout_days: int = 0
    avg_sleep_quality: float = 5.0
    avg_calories_burned: float = 0.0

    # Finance
    total_spent: float = 0.0
    prev_total_spent: float = 0.0
    estimated_income: float = 0.0

    # Raw values for sub-metric storage
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class ScoreResult:
    productivity_score: float = 0.0
    focus_score: float = 0.0
    learning_score: float = 0.0
    health_score: float = 0.0
    financial_health_score: float = 0.0
    burnout_risk_score: float = 0.0
    overall_life_score: float = 0.0
    burnout_risk_level: str = "low"
    metrics: dict[str, Any] = field(default_factory=dict)


def _clamp(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, val))


def _normalize(val: float, target: float, steepness: float = 1.0) -> float:
    """Sigmoid-like normalization: returns 0-100 where target → ~80 pts."""
    if target == 0:
        return 0.0
    ratio = val / target
    score = (1 - math.exp(-steepness * ratio)) / (1 - math.exp(-steepness)) * 80
    return _clamp(score + ratio * 20)


def score_productivity(data: WeeklyData) -> tuple[float, dict]:
    cfg = SCORING_CONFIG["productivity"]
    w = cfg["weights"]
    days = max(data.days_with_calendar, 5)  # normalize over work week

    daily_deep = data.deep_work_hours / days
    deep_score = _clamp(daily_deep / cfg["deep_work_hours_target"] * 100)

    meeting_ratio = data.meeting_hours / max(data.total_calendar_hours, 1)
    meeting_score = _clamp((1 - meeting_ratio / cfg["meeting_ratio_max"]) * 100)

    excess_switches = max(0, data.context_switches - 4)
    switch_score = _clamp(100 - excess_switches * cfg["context_switch_penalty"])

    final = (
        w["deep_work"] * deep_score
        + w["meeting_ratio"] * meeting_score
        + w["context_switches"] * switch_score
    )
    return _clamp(final), {
        "deep_work_score": deep_score,
        "meeting_ratio_score": meeting_score,
        "context_switch_score": switch_score,
        "daily_deep_hours": round(daily_deep, 2),
        "meeting_ratio_pct": round(meeting_ratio * 100, 1),
    }


def score_focus(data: WeeklyData) -> tuple[float, dict]:
    cfg = SCORING_CONFIG["focus"]
    w = cfg["weights"]
    target = cfg["avg_block_target_mins"]

    block_score = _clamp(data.avg_focus_block_mins / target * 100)
    deep_ratio = data.deep_work_hours / max(data.total_calendar_hours, 1)
    deep_ratio_score = _clamp(deep_ratio / 0.50 * 100)

    final = w["block_length"] * block_score + w["deep_work_ratio"] * deep_ratio_score
    return _clamp(final), {"avg_focus_block_mins": data.avg_focus_block_mins, "deep_ratio_pct": round(deep_ratio * 100, 1)}


def score_learning(data: WeeklyData) -> tuple[float, dict]:
    cfg = SCORING_CONFIG["learning"]
    w = cfg["weights"]

    github_score = _clamp(data.commits / cfg["target_commits_week"] * 100)
    # Hard problems worth 3x, medium 2x, easy 1x
    weighted_lc = data.lc_problems_solved + data.lc_hard_solved * 2
    lc_score = _clamp(weighted_lc / cfg["target_lc_problems_week"] * 100)
    lc_score += min(10, data.lc_streak * 0.5)  # streak bonus

    final = w["github"] * github_score + w["leetcode"] * lc_score
    return _clamp(final), {
        "github_score": github_score,
        "leetcode_score": lc_score,
        "commits": data.commits,
        "lc_solved": data.lc_problems_solved,
    }


def score_health(data: WeeklyData) -> tuple[float, dict]:
    cfg = SCORING_CONFIG["health"]
    w = cfg["weights"]

    sleep_score = _clamp(data.avg_sleep_hours / cfg["sleep_target"] * 100)
    if data.avg_sleep_hours < 6:
        sleep_score *= 0.6  # severe penalty for severe deprivation

    steps_score = _clamp(data.avg_steps / cfg["steps_target"] * 100)
    workout_score = _clamp(data.workout_days / cfg["workout_days_target"] * 100)

    final = w["sleep"] * sleep_score + w["steps"] * steps_score + w["workouts"] * workout_score
    return _clamp(final), {
        "sleep_score": sleep_score,
        "steps_score": steps_score,
        "workout_score": workout_score,
        "avg_sleep": data.avg_sleep_hours,
    }


def score_financial(data: WeeklyData) -> tuple[float, dict]:
    cfg = SCORING_CONFIG["financial"]
    w = cfg["weights"]

    savings_rate = 0.0
    savings_score = 50.0  # neutral when no income data
    if data.estimated_income > 0:
        savings_rate = max(0, 1 - data.total_spent / data.estimated_income)
        savings_score = _clamp(savings_rate / cfg["savings_rate_target"] * 80)

    stability_score = 100.0
    if data.prev_total_spent > 0:
        change_ratio = abs(data.total_spent - data.prev_total_spent) / data.prev_total_spent
        stability_score = _clamp(100 - change_ratio * 200)

    final = w["savings_rate"] * savings_score + w["spending_stability"] * stability_score
    return _clamp(final), {
        "savings_rate_pct": round(savings_rate * 100, 1),
        "spending_stability_score": stability_score,
        "total_spent": data.total_spent,
    }


def score_burnout(data: WeeklyData) -> tuple[float, str, dict]:
    cfg = SCORING_CONFIG["burnout"]
    risk = 0.0

    # Overwork
    total_work_hours = data.deep_work_hours + data.meeting_hours + data.coding_hours
    if total_work_hours > cfg["overwork_hours_threshold"]:
        risk += (total_work_hours - cfg["overwork_hours_threshold"]) * 2

    # Sleep deprivation
    if data.avg_sleep_hours < cfg["sleep_deprivation_threshold"]:
        risk += (cfg["sleep_deprivation_threshold"] - data.avg_sleep_hours) * 15

    # No rest days
    active_days = max(data.days_with_calendar, data.github_active_days)
    if active_days >= cfg["no_rest_day_threshold"]:
        risk += 20

    # Low steps (sedentary)
    if data.avg_steps < 3000:
        risk += 10

    risk_score = _clamp(risk)

    if risk_score < 25:
        level = "low"
    elif risk_score < 50:
        level = "moderate"
    elif risk_score < 75:
        level = "high"
    else:
        level = "critical"

    return risk_score, level, {
        "overwork_hours": round(total_work_hours, 1),
        "sleep_deprivation": data.avg_sleep_hours < cfg["sleep_deprivation_threshold"],
        "no_rest_days": active_days >= cfg["no_rest_day_threshold"],
    }


def compute_overall(p: float, f: float, l: float, h: float, fin: float) -> float:
    w = SCORING_CONFIG["overall"]["weights"]
    return _clamp(
        w["productivity"] * p + w["focus"] * f + w["learning"] * l + w["health"] * h + w["financial"] * fin
    )


def compute_scores(data: WeeklyData) -> ScoreResult:
    prod, prod_metrics = score_productivity(data)
    focus, focus_metrics = score_focus(data)
    learn, learn_metrics = score_learning(data)
    health, health_metrics = score_health(data)
    fin, fin_metrics = score_financial(data)
    burnout, burnout_level, burnout_metrics = score_burnout(data)
    overall = compute_overall(prod, focus, learn, health, fin)

    return ScoreResult(
        productivity_score=round(prod, 1),
        focus_score=round(focus, 1),
        learning_score=round(learn, 1),
        health_score=round(health, 1),
        financial_health_score=round(fin, 1),
        burnout_risk_score=round(burnout, 1),
        overall_life_score=round(overall, 1),
        burnout_risk_level=burnout_level,
        metrics={
            "productivity": prod_metrics,
            "focus": focus_metrics,
            "learning": learn_metrics,
            "health": health_metrics,
            "financial": fin_metrics,
            "burnout": burnout_metrics,
        },
    )
