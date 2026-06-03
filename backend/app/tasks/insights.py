"""Celery tasks for scoring, AI insights, and PDF reports — MongoDB/Beanie version."""
import asyncio
from datetime import date, timedelta

import structlog

from app.tasks.celery_app import celery_app

log = structlog.get_logger()


def _run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


async def _ensure_beanie():
    from app.database import init_db
    await init_db()


@celery_app.task(name="app.tasks.insights.compute_scores_for_all")
def compute_scores_for_all():
    _run(_do_compute_all())


async def _do_compute_all():
    await _ensure_beanie()
    from app.models.user import User
    users = await User.find(User.is_active == True).to_list()
    for user in users:
        compute_user_scores.delay(str(user.id))


@celery_app.task(name="app.tasks.insights.compute_user_scores", bind=True, max_retries=2)
def compute_user_scores(self, user_id: str):
    try:
        _run(_do_compute_user_scores(user_id))
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)


async def _do_compute_user_scores(user_id: str):
    import uuid
    await _ensure_beanie()

    from app.models.activity import CalendarEvent, GitHubActivity, LeetCodeActivity, FitnessRecord, ExpenseRecord
    from app.models.scores import UserScore, ScorePeriod, BurnoutRisk
    from app.scoring.engine import WeeklyData, compute_scores

    uid = uuid.UUID(user_id)
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)

    cal_events = await CalendarEvent.find(
        CalendarEvent.user_id == uid,
        CalendarEvent.calendar_date >= week_start,
        CalendarEvent.calendar_date <= today,
    ).to_list()

    gh = await GitHubActivity.find(
        GitHubActivity.user_id == uid,
        GitHubActivity.activity_date >= week_start,
        GitHubActivity.activity_date <= today,
    ).to_list()

    lc = await LeetCodeActivity.find(
        LeetCodeActivity.user_id == uid,
        LeetCodeActivity.activity_date >= week_start,
        LeetCodeActivity.activity_date <= today,
    ).to_list()

    fit = await FitnessRecord.find(
        FitnessRecord.user_id == uid,
        FitnessRecord.record_date >= week_start,
        FitnessRecord.record_date <= today,
    ).to_list()

    exp = await ExpenseRecord.find(
        ExpenseRecord.user_id == uid,
        ExpenseRecord.transaction_date >= week_start,
        ExpenseRecord.transaction_date <= today,
    ).to_list()

    def avg(vals):
        vals = [v for v in vals if v is not None]
        return sum(vals) / len(vals) if vals else 0.0

    lc_sorted = sorted(lc, key=lambda x: x.activity_date, reverse=True)
    lc_streak = lc_sorted[0].streak_days if lc_sorted else 0

    data = WeeklyData(
        deep_work_hours=sum(e.duration_minutes for e in cal_events if e.event_type == "deep_work") / 60,
        meeting_hours=sum(e.duration_minutes for e in cal_events if e.event_type == "meeting") / 60,
        study_hours=sum(e.duration_minutes for e in cal_events if e.event_type == "study") / 60,
        total_calendar_hours=sum(e.duration_minutes for e in cal_events) / 60,
        context_switches=len([e for e in cal_events if e.event_type == "meeting"]),
        avg_focus_block_mins=avg([e.duration_minutes for e in cal_events if e.event_type == "deep_work"]),
        days_with_calendar=len(set(e.calendar_date for e in cal_events)),
        commits=sum(g.commits for g in gh),
        coding_hours=sum(g.coding_hours_estimate for g in gh),
        github_active_days=len([g for g in gh if g.commits > 0]),
        lc_problems_solved=sum(l.problems_solved for l in lc),
        lc_hard_solved=sum(l.hard_solved for l in lc),
        lc_streak=lc_streak,
        avg_sleep_hours=avg([f.sleep_hours for f in fit]),
        avg_steps=avg([f.steps for f in fit]),
        workout_days=len([f for f in fit if f.workout_duration_minutes]),
        total_spent=sum(e.amount for e in exp),
    )

    scores = compute_scores(data)

    existing = await UserScore.find_one(
        UserScore.user_id == uid,
        UserScore.period == ScorePeriod.WEEKLY,
        UserScore.period_start == week_start,
    )

    if existing:
        for k in ["productivity_score", "focus_score", "learning_score", "health_score",
                  "financial_health_score", "burnout_risk_score", "overall_life_score", "metrics"]:
            setattr(existing, k, getattr(scores, k))
        existing.burnout_risk_level = BurnoutRisk(scores.burnout_risk_level)
        await existing.save()
    else:
        await UserScore(
            user_id=uid,
            period=ScorePeriod.WEEKLY,
            period_start=week_start,
            period_end=week_end,
            productivity_score=scores.productivity_score,
            focus_score=scores.focus_score,
            learning_score=scores.learning_score,
            health_score=scores.health_score,
            financial_health_score=scores.financial_health_score,
            burnout_risk_score=scores.burnout_risk_score,
            overall_life_score=scores.overall_life_score,
            burnout_risk_level=BurnoutRisk(scores.burnout_risk_level),
            metrics=scores.metrics,
        ).insert()

    log.info("scores_computed", user_id=user_id, overall=scores.overall_life_score)

    if scores.burnout_risk_level in ("high", "critical"):
        send_burnout_alert.delay(user_id, scores.burnout_risk_level, scores.burnout_risk_score)


@celery_app.task(name="app.tasks.insights.generate_weekly_insights_all")
def generate_weekly_insights_all():
    _run(_do_generate_weekly_all())


async def _do_generate_weekly_all():
    await _ensure_beanie()
    from app.models.user import User
    users = await User.find(User.is_active == True).to_list()
    for user in users:
        generate_user_weekly_insight.delay(str(user.id))


@celery_app.task(name="app.tasks.insights.generate_user_weekly_insight", bind=True, max_retries=2)
def generate_user_weekly_insight(self, user_id: str):
    try:
        _run(_do_generate_insight(user_id))
    except Exception as exc:
        raise self.retry(exc=exc, countdown=120)


async def _do_generate_insight(user_id: str):
    import uuid
    await _ensure_beanie()

    from app.models.scores import UserScore, Insight, ScorePeriod
    from app.ai.insight_engine import generate_insight
    from app.scoring.engine import ScoreResult

    uid = uuid.UUID(user_id)
    today = date.today()
    period_start = today - timedelta(days=today.weekday())

    current_score = await UserScore.find_one(
        UserScore.user_id == uid,
        UserScore.period == ScorePeriod.WEEKLY,
        UserScore.period_start == period_start,
    )
    if not current_score:
        return

    prev_score = await UserScore.find_one(
        UserScore.user_id == uid,
        UserScore.period == ScorePeriod.WEEKLY,
        UserScore.period_start == period_start - timedelta(weeks=1),
    )

    curr = ScoreResult(**{k: getattr(current_score, k) for k in ScoreResult.__dataclass_fields__})
    prev = ScoreResult(**{k: getattr(prev_score, k) for k in ScoreResult.__dataclass_fields__}) if prev_score else None

    insight_data = await generate_insight("weekly", curr, prev, current_score.metrics or {})

    await Insight(
        user_id=uid,
        period=ScorePeriod.WEEKLY,
        period_start=period_start,
        title=insight_data.get("title", "Weekly Review"),
        summary=insight_data.get("summary", ""),
        recommendations=insight_data.get("recommendations"),
        highlights=insight_data.get("highlights"),
        warnings=insight_data.get("warnings"),
        raw_ai_response=str(insight_data),
    ).insert()
    log.info("weekly_insight_generated", user_id=user_id)


@celery_app.task(name="app.tasks.insights.generate_monthly_reports_all")
def generate_monthly_reports_all():
    _run(_do_monthly_all())


async def _do_monthly_all():
    await _ensure_beanie()
    from app.models.user import User
    from app.models.scores import Report

    users = await User.find(User.is_active == True).to_list()
    today = date.today()
    last_month_end = today.replace(day=1) - timedelta(days=1)
    last_month_start = last_month_end.replace(day=1)

    for user in users:
        report = Report(
            user_id=user.id,
            report_type="monthly",
            period_start=last_month_start,
            period_end=last_month_end,
            status="pending",
        )
        await report.insert()
        generate_report_task.delay(str(report.id))


@celery_app.task(name="app.tasks.insights.generate_report_task", bind=True)
def generate_report_task(self, report_id: str):
    try:
        _run(_do_generate_report(report_id))
    except Exception as exc:
        log.error("report_generation_failed", report_id=report_id, error=str(exc))


async def _do_generate_report(report_id: str):
    import uuid, os
    await _ensure_beanie()

    from app.models.scores import Report, UserScore, ScorePeriod

    report = await Report.find_one(Report.id == uuid.UUID(report_id))
    if not report:
        return

    report.status = "generating"
    await report.save()

    scores = await UserScore.find(
        UserScore.user_id == report.user_id,
        UserScore.period == ScorePeriod.WEEKLY,
        UserScore.period_start >= report.period_start,
        UserScore.period_end <= report.period_end,
    ).sort(+UserScore.period_start).to_list()

    pdf_path = await _build_pdf_report(report, scores)
    report.file_path = pdf_path
    report.status = "ready"
    if pdf_path and os.path.exists(pdf_path):
        report.file_size_bytes = os.path.getsize(pdf_path)
    await report.save()
    log.info("report_generated", report_id=report_id)


async def _build_pdf_report(report, scores) -> str:
    import os
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet

    os.makedirs("/tmp/reports", exist_ok=True)
    path = f"/tmp/reports/report_{report.id}.pdf"
    doc = SimpleDocTemplate(path, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(f"Life Dashboard OS — {report.report_type.title()} Report", styles["Title"]),
        Paragraph(f"Period: {report.period_start} to {report.period_end}", styles["Normal"]),
        Spacer(1, 20),
    ]
    if scores:
        data = [["Week", "Productivity", "Focus", "Learning", "Health", "Burnout", "Overall"]]
        for s in scores:
            data.append([str(s.period_start), f"{s.productivity_score:.0f}", f"{s.focus_score:.0f}",
                         f"{s.learning_score:.0f}", f"{s.health_score:.0f}", f"{s.burnout_risk_score:.0f}",
                         f"{s.overall_life_score:.0f}"])
        t = Table(data)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))
        elements.append(t)
    doc.build(elements)
    return path


@celery_app.task(name="app.tasks.insights.send_burnout_alert")
def send_burnout_alert(user_id: str, level: str, score: float):
    _run(_do_burnout_alert(user_id, level, score))


async def _do_burnout_alert(user_id: str, level: str, score: float):
    import uuid
    await _ensure_beanie()
    from app.models.scores import Notification

    await Notification(
        user_id=uuid.UUID(user_id),
        type="burnout_alert",
        title=f"Burnout Risk: {level.upper()}",
        message=f"Your burnout risk score is {score:.0f}/100 ({level}). Consider reducing your workload.",
    ).insert()
    log.warning("burnout_alert_sent", user_id=user_id, level=level)
