from celery import Celery
from celery.schedules import crontab
from app.config import settings

celery_app = Celery(
    "life_dashboard",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.data_collection",
        "app.tasks.insights",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    result_expires=3600,
    beat_schedule={
        # Sync all active integrations every 6 hours
        "sync-all-integrations": {
            "task": "app.tasks.data_collection.sync_all_users",
            "schedule": crontab(minute=0, hour="*/6"),
        },
        # Generate daily scores at midnight
        "compute-daily-scores": {
            "task": "app.tasks.insights.compute_scores_for_all",
            "schedule": crontab(minute=5, hour=0),
        },
        # Generate weekly insights on Monday morning
        "generate-weekly-insights": {
            "task": "app.tasks.insights.generate_weekly_insights_all",
            "schedule": crontab(minute=30, hour=7, day_of_week=1),
        },
        # Generate monthly reports on 1st of month
        "generate-monthly-reports": {
            "task": "app.tasks.insights.generate_monthly_reports_all",
            "schedule": crontab(minute=0, hour=8, day_of_month=1),
        },
        # Clean expired sessions daily
        "cleanup-sessions": {
            "task": "app.tasks.data_collection.cleanup_expired_sessions",
            "schedule": crontab(minute=0, hour=3),
        },
    },
)
