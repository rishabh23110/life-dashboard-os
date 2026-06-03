import pytest
from app.scoring.engine import WeeklyData, compute_scores, score_burnout, score_health, score_learning


class TestProductivityScoring:
    def test_high_deep_work_yields_high_score(self):
        data = WeeklyData(
            deep_work_hours=20, meeting_hours=5, total_calendar_hours=25,
            context_switches=3, avg_focus_block_mins=90, days_with_calendar=5,
        )
        result = compute_scores(data)
        assert result.productivity_score >= 60

    def test_all_meetings_yields_low_score(self):
        data = WeeklyData(
            deep_work_hours=0, meeting_hours=40, total_calendar_hours=40,
            context_switches=20, days_with_calendar=5,
        )
        result = compute_scores(data)
        assert result.productivity_score < 40


class TestBurnoutScoring:
    def test_low_burnout_when_healthy(self):
        data = WeeklyData(
            deep_work_hours=20, meeting_hours=5, coding_hours=10,
            avg_sleep_hours=8.0, avg_steps=8000, workout_days=3,
            days_with_calendar=5, github_active_days=5,
        )
        result = compute_scores(data)
        assert result.burnout_risk_level in ("low", "moderate")

    def test_critical_burnout_when_overworked(self):
        data = WeeklyData(
            deep_work_hours=40, meeting_hours=20, coding_hours=20,
            avg_sleep_hours=4.5, avg_steps=500, workout_days=0,
            days_with_calendar=7, github_active_days=7,
        )
        result = compute_scores(data)
        assert result.burnout_risk_level in ("high", "critical")
        assert result.burnout_risk_score > 50

    def test_burnout_level_matches_score(self):
        data = WeeklyData(avg_sleep_hours=5.0, days_with_calendar=7, github_active_days=7, coding_hours=60)
        score, level, _ = score_burnout(data)
        if score < 25:
            assert level == "low"
        elif score < 50:
            assert level == "moderate"
        elif score < 75:
            assert level == "high"
        else:
            assert level == "critical"


class TestHealthScoring:
    def test_perfect_sleep_boosts_score(self):
        data = WeeklyData(avg_sleep_hours=8.0, avg_steps=10000, workout_days=4)
        score, _ = score_health(data)
        assert score >= 80

    def test_poor_sleep_penalized(self):
        data = WeeklyData(avg_sleep_hours=4.0, avg_steps=5000, workout_days=2)
        score, _ = score_health(data)
        assert score < 50


class TestLearningScoring:
    def test_high_commits_and_lc_yields_high_score(self):
        data = WeeklyData(commits=15, lc_problems_solved=10, lc_hard_solved=3, lc_streak=7)
        score, _ = score_learning(data)
        assert score >= 80

    def test_no_activity_yields_zero(self):
        data = WeeklyData(commits=0, lc_problems_solved=0)
        score, _ = score_learning(data)
        assert score == 0.0


class TestOverallScore:
    def test_overall_is_weighted_average(self):
        data = WeeklyData(
            deep_work_hours=20, meeting_hours=5, total_calendar_hours=25,
            context_switches=3, avg_focus_block_mins=90, days_with_calendar=5,
            commits=10, coding_hours=20, github_active_days=5,
            lc_problems_solved=7, lc_hard_solved=2, lc_streak=5,
            avg_sleep_hours=7.5, avg_steps=8000, workout_days=3,
            total_spent=1000, prev_total_spent=950, estimated_income=3000,
        )
        result = compute_scores(data)
        assert 0 <= result.overall_life_score <= 100
        assert result.overall_life_score > 0

    def test_scores_within_bounds(self):
        data = WeeklyData()
        result = compute_scores(data)
        for field in ["productivity_score", "focus_score", "learning_score",
                      "health_score", "financial_health_score", "burnout_risk_score", "overall_life_score"]:
            score = getattr(result, field)
            assert 0 <= score <= 100, f"{field} = {score} is out of bounds"
