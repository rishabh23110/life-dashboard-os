from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, Query, status

from app.core.auth import CurrentUser
from app.models.activity import (
    CalendarEvent, GitHubActivity, LeetCodeActivity,
    ExpenseRecord, FitnessRecord, ExpenseCategory,
)
from app.models.scores import UserScore, Insight, ScorePeriod
from app.models.oauth import OAuthAccount
from app.schemas.dashboard import (
    DashboardOverview, ScoreSnapshot, InsightResponse,
    CalendarMetrics, GitHubMetrics, LeetCodeMetrics,
    FinanceMetrics, FitnessMetrics, ExpenseCreate, FitnessCreate, OnboardingData,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview", response_model=DashboardOverview)
async def get_overview(current_user: CurrentUser):
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    prev_week_start = week_start - timedelta(weeks=1)

    current_scores = await UserScore.find_one(
        UserScore.user_id == current_user.id,
        UserScore.period == ScorePeriod.WEEKLY,
        UserScore.period_start == week_start,
    )
    prev_scores = await UserScore.find_one(
        UserScore.user_id == current_user.id,
        UserScore.period == ScorePeriod.WEEKLY,
        UserScore.period_start == prev_week_start,
    )
    latest_insight = await Insight.find(
        Insight.user_id == current_user.id
    ).sort(-Insight.created_at).limit(1).first_or_none()

    oauth_accounts = await OAuthAccount.find(OAuthAccount.user_id == current_user.id).to_list()
    connected = [acc.provider.value for acc in oauth_accounts]

    streak = await _calculate_activity_streak(current_user.id, today)

    return DashboardOverview(
        current_scores=ScoreSnapshot.model_validate(current_scores.model_dump()) if current_scores else None,
        prev_scores=ScoreSnapshot.model_validate(prev_scores.model_dump()) if prev_scores else None,
        latest_insight=InsightResponse.model_validate(latest_insight.model_dump()) if latest_insight else None,
        streak_days=streak,
        connected_integrations=connected,
    )


async def _calculate_activity_streak(user_id, today: date) -> int:
    streak = 0
    check_date = today
    for _ in range(365):
        count = await GitHubActivity.find(
            GitHubActivity.user_id == user_id,
            GitHubActivity.activity_date == check_date,
            GitHubActivity.commits > 0,
        ).count()
        if count > 0:
            streak += 1
            check_date -= timedelta(days=1)
        else:
            break
    return streak


@router.get("/scores", response_model=list[ScoreSnapshot])
async def get_scores(
    current_user: CurrentUser,
    period: ScorePeriod = Query(ScorePeriod.WEEKLY),
    limit: int = Query(12, le=52),
):
    scores = await UserScore.find(
        UserScore.user_id == current_user.id,
        UserScore.period == period,
    ).sort(-UserScore.period_start).limit(limit).to_list()
    return [ScoreSnapshot.model_validate(s.model_dump()) for s in scores]


@router.get("/insights", response_model=list[InsightResponse])
async def get_insights(
    current_user: CurrentUser,
    period: ScorePeriod | None = Query(None),
    limit: int = Query(10, le=50),
):
    q = Insight.find(Insight.user_id == current_user.id)
    if period:
        q = q.find(Insight.period == period)
    insights = await q.sort(-Insight.created_at).limit(limit).to_list()
    return [InsightResponse.model_validate(i.model_dump()) for i in insights]


@router.get("/metrics/calendar", response_model=CalendarMetrics)
async def get_calendar_metrics(
    current_user: CurrentUser,
    start: date = Query(default_factory=lambda: date.today() - timedelta(days=7)),
    end: date = Query(default_factory=date.today),
):
    events = await CalendarEvent.find(
        CalendarEvent.user_id == current_user.id,
        CalendarEvent.calendar_date >= start,
        CalendarEvent.calendar_date <= end,
    ).to_list()

    meeting_mins = sum(e.duration_minutes for e in events if e.event_type == "meeting")
    deep_work_mins = sum(e.duration_minutes for e in events if e.event_type == "deep_work")
    study_mins = sum(e.duration_minutes for e in events if e.event_type == "study")
    total_mins = sum(e.duration_minutes for e in events)
    days = (end - start).days + 1
    available_mins = days * 8 * 60

    return CalendarMetrics(
        total_events=len(events),
        meeting_hours=round(meeting_mins / 60, 1),
        deep_work_hours=round(deep_work_mins / 60, 1),
        study_hours=round(study_mins / 60, 1),
        free_time_hours=round((available_mins - total_mins) / 60, 1),
        context_switches=len([e for e in events if e.event_type == "meeting"]),
        calendar_utilization_pct=round(min(total_mins / available_mins * 100, 100), 1),
    )


@router.get("/metrics/github", response_model=GitHubMetrics)
async def get_github_metrics(
    current_user: CurrentUser,
    start: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end: date = Query(default_factory=date.today),
):
    activities = await GitHubActivity.find(
        GitHubActivity.user_id == current_user.id,
        GitHubActivity.activity_date >= start,
        GitHubActivity.activity_date <= end,
    ).sort(+GitHubActivity.activity_date).to_list()

    all_langs: dict[str, int] = {}
    for a in activities:
        if a.languages:
            for lang, count in a.languages.items():
                all_langs[lang] = all_langs.get(lang, 0) + count

    top_langs = dict(sorted(all_langs.items(), key=lambda x: x[1], reverse=True)[:5])
    active_days = len([a for a in activities if a.commits > 0])
    streak = _streak_from_activity_dates([a.activity_date for a in activities if a.commits > 0])

    return GitHubMetrics(
        total_commits=sum(a.commits for a in activities),
        total_prs=sum(a.pull_requests for a in activities),
        coding_hours_estimate=round(sum(a.coding_hours_estimate for a in activities), 1),
        active_days=active_days,
        current_streak=streak["current"],
        longest_streak=streak["longest"],
        top_languages=top_langs,
    )


def _streak_from_activity_dates(dates: list[date]) -> dict:
    if not dates:
        return {"current": 0, "longest": 0}
    sorted_dates = sorted(set(dates), reverse=True)
    today = date.today()
    current = 0
    for i, d in enumerate(sorted_dates):
        if d == today - timedelta(days=i):
            current += 1
        else:
            break
    longest = current
    temp = 1
    for i in range(1, len(sorted_dates)):
        if (sorted_dates[i - 1] - sorted_dates[i]).days == 1:
            temp += 1
            longest = max(longest, temp)
        else:
            temp = 1
    return {"current": current, "longest": max(longest, current)}


@router.get("/metrics/leetcode", response_model=LeetCodeMetrics)
async def get_leetcode_metrics(
    current_user: CurrentUser,
    start: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end: date = Query(default_factory=date.today),
):
    activities = await LeetCodeActivity.find(
        LeetCodeActivity.user_id == current_user.id,
        LeetCodeActivity.activity_date >= start,
        LeetCodeActivity.activity_date <= end,
    ).sort(-LeetCodeActivity.activity_date).to_list()

    latest = activities[0] if activities else None
    total_days = (end - start).days + 1
    days_with = len([a for a in activities if a.problems_solved > 0])

    return LeetCodeMetrics(
        total_solved=sum(a.problems_solved for a in activities),
        easy_solved=sum(a.easy_solved for a in activities),
        medium_solved=sum(a.medium_solved for a in activities),
        hard_solved=sum(a.hard_solved for a in activities),
        acceptance_rate=latest.acceptance_rate if latest else None,
        current_streak=latest.streak_days if latest else 0,
        recent_solved_per_day=round(sum(a.problems_solved for a in activities) / max(days_with, 1), 2),
        contest_count=len([a for a in activities if a.contest_participated]),
    )


@router.get("/metrics/finance", response_model=FinanceMetrics)
async def get_finance_metrics(
    current_user: CurrentUser,
    year: int = Query(default_factory=lambda: date.today().year),
    month: int = Query(default_factory=lambda: date.today().month),
):
    from calendar import monthrange
    start = date(year, month, 1)
    end = date(year, month, monthrange(year, month)[1])

    expenses = await ExpenseRecord.find(
        ExpenseRecord.user_id == current_user.id,
        ExpenseRecord.transaction_date >= start,
        ExpenseRecord.transaction_date <= end,
    ).to_list()

    by_category: dict[str, float] = {}
    for e in expenses:
        by_category[e.category.value] = by_category.get(e.category.value, 0) + e.amount

    total = sum(e.amount for e in expenses)
    subs = sum(e.amount for e in expenses if e.category == ExpenseCategory.SUBSCRIPTIONS)
    largest_cat = max(by_category, key=by_category.get) if by_category else "none"

    # Previous month
    from datetime import timedelta
    prev_start = (start - timedelta(days=1)).replace(day=1)
    prev_end = start - timedelta(days=1)
    prev_expenses = await ExpenseRecord.find(
        ExpenseRecord.user_id == current_user.id,
        ExpenseRecord.transaction_date >= prev_start,
        ExpenseRecord.transaction_date <= prev_end,
    ).to_list()
    prev_total = sum(e.amount for e in prev_expenses)
    mom_change = ((total - prev_total) / prev_total * 100) if prev_total > 0 else 0

    return FinanceMetrics(
        total_spent=round(total, 2),
        total_income=None,
        savings_rate=0.0,
        by_category={k: round(v, 2) for k, v in by_category.items()},
        largest_category=largest_cat,
        subscription_total=round(subs, 2),
        month_over_month_change_pct=round(mom_change, 1),
    )


@router.get("/metrics/fitness", response_model=FitnessMetrics)
async def get_fitness_metrics(
    current_user: CurrentUser,
    start: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end: date = Query(default_factory=date.today),
):
    records = await FitnessRecord.find(
        FitnessRecord.user_id == current_user.id,
        FitnessRecord.record_date >= start,
        FitnessRecord.record_date <= end,
    ).to_list()

    def avg(vals):
        vals = [v for v in vals if v is not None]
        return round(sum(vals) / len(vals), 1) if vals else 0.0

    workout_days = len([r for r in records if r.workout_duration_minutes and r.workout_duration_minutes > 0])
    total_days = (end - start).days + 1

    return FitnessMetrics(
        avg_steps=avg([r.steps for r in records]),
        avg_sleep_hours=avg([r.sleep_hours for r in records]),
        avg_calories_burned=avg([r.calories_burned for r in records]),
        workout_days=workout_days,
        avg_workout_duration=avg([r.workout_duration_minutes for r in records if r.workout_duration_minutes]),
        sleep_quality_avg=avg([r.sleep_quality for r in records]),
        recovery_score=min(100.0, workout_days / max(total_days, 1) * 100 * 1.5),
    )


@router.post("/expenses", status_code=status.HTTP_201_CREATED)
async def add_expense(body: ExpenseCreate, current_user: CurrentUser):
    expense = ExpenseRecord(
        user_id=current_user.id,
        amount=body.amount,
        currency=body.currency,
        category=ExpenseCategory(body.category),
        description=body.description,
        transaction_date=body.transaction_date,
        is_recurring=body.is_recurring,
        source="manual",
    )
    await expense.insert()
    return {"message": "Expense added.", "id": str(expense.id)}


@router.post("/fitness", status_code=status.HTTP_201_CREATED)
async def add_fitness_record(body: FitnessCreate, current_user: CurrentUser):
    record = FitnessRecord(user_id=current_user.id, **body.model_dump())
    await record.insert()
    return {"message": "Fitness record saved.", "id": str(record.id)}


@router.post("/onboarding")
async def complete_onboarding(body: OnboardingData, current_user: CurrentUser):
    current_user.timezone = body.timezone
    current_user.onboarding_completed = True
    await current_user.save()
    return {"message": "Onboarding complete."}
