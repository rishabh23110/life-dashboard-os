"""
Celery tasks for pulling data from connected integrations.
Uses Beanie (MongoDB) instead of SQLAlchemy.
"""
import asyncio
from datetime import date, timedelta
from typing import Any

import httpx
import structlog

from app.tasks.celery_app import celery_app

log = structlog.get_logger()


def _run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


async def _ensure_beanie():
    """Bootstrap Beanie for use inside a Celery worker process."""
    from app.database import init_db
    await init_db()


# ──────────────────────────── GitHub ────────────────────────────

@celery_app.task(name="app.tasks.data_collection.sync_github_task", bind=True, max_retries=3)
def sync_github_task(self, user_id: str, github_username: str):
    try:
        _run(_sync_github(user_id, github_username))
    except Exception as exc:
        log.error("sync_github_failed", user_id=user_id, error=str(exc))
        raise self.retry(exc=exc, countdown=60 * 2 ** self.request.retries)


async def _sync_github(user_id: str, github_username: str):
    import uuid
    await _ensure_beanie()

    from app.models.activity import GitHubActivity
    from app.models.oauth import OAuthAccount, OAuthProvider
    from app.core.security import decrypt_secret

    uid = uuid.UUID(user_id)
    account = await OAuthAccount.find_one(
        OAuthAccount.user_id == uid,
        OAuthAccount.provider == OAuthProvider.GITHUB,
    )
    if not account or not account.access_token_encrypted:
        return

    token = decrypt_secret(account.access_token_encrypted)
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    today = date.today()
    start = today - timedelta(days=30)

    async with httpx.AsyncClient(timeout=30) as client:
        events_resp = await client.get(
            f"https://api.github.com/users/{github_username}/events",
            headers=headers,
            params={"per_page": 100},
        )

    if events_resp.status_code != 200:
        log.warning("github_api_error", status=events_resp.status_code)
        return

    daily_data: dict[date, dict[str, Any]] = {}
    for event in events_resp.json():
        try:
            event_date = date.fromisoformat(event["created_at"][:10])
        except Exception:
            continue
        if event_date < start:
            continue
        if event_date not in daily_data:
            daily_data[event_date] = {"commits": 0, "prs": 0, "issues_opened": 0, "repos": set()}

        etype = event.get("type", "")
        if etype == "PushEvent":
            daily_data[event_date]["commits"] += len(event.get("payload", {}).get("commits", []))
            daily_data[event_date]["repos"].add(event.get("repo", {}).get("name", ""))
        elif etype == "PullRequestEvent" and event.get("payload", {}).get("action") == "opened":
            daily_data[event_date]["prs"] += 1
        elif etype == "IssuesEvent" and event.get("payload", {}).get("action") == "opened":
            daily_data[event_date]["issues_opened"] += 1

    for activity_date, data in daily_data.items():
        existing = await GitHubActivity.find_one(
            GitHubActivity.user_id == uid,
            GitHubActivity.activity_date == activity_date,
        )
        if existing:
            existing.commits = data["commits"]
            existing.pull_requests = data["prs"]
            existing.issues_opened = data["issues_opened"]
            existing.repos_contributed = len(data["repos"])
            existing.coding_hours_estimate = data["commits"] * 0.5
            await existing.save()
        else:
            await GitHubActivity(
                user_id=uid,
                github_username=github_username,
                activity_date=activity_date,
                commits=data["commits"],
                pull_requests=data["prs"],
                issues_opened=data["issues_opened"],
                repos_contributed=len(data["repos"]),
                coding_hours_estimate=data["commits"] * 0.5,
            ).insert()

    log.info("github_sync_complete", user_id=user_id, days=len(daily_data))


# ──────────────────────────── LeetCode ────────────────────────────

@celery_app.task(name="app.tasks.data_collection.sync_leetcode_task", bind=True, max_retries=3)
def sync_leetcode_task(self, user_id: str, leetcode_username: str):
    try:
        _run(_sync_leetcode(user_id, leetcode_username))
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60 * 2 ** self.request.retries)


async def _sync_leetcode(user_id: str, leetcode_username: str):
    import uuid
    await _ensure_beanie()

    from app.models.activity import LeetCodeActivity

    query = """
    query getUserProfile($username: String!) {
        matchedUser(username: $username) {
            submitStats { acSubmissionNum { difficulty count } }
            userCalendar { streak }
        }
    }
    """
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(
            "https://leetcode.com/graphql",
            json={"query": query, "variables": {"username": leetcode_username}},
            headers={"Content-Type": "application/json"},
        )
    if resp.status_code != 200:
        return

    data = resp.json().get("data", {}).get("matchedUser")
    if not data:
        return

    stats = {s["difficulty"]: s["count"] for s in data.get("submitStats", {}).get("acSubmissionNum", [])}
    streak = data.get("userCalendar", {}).get("streak", 0)
    today = date.today()
    uid = uuid.UUID(user_id)

    existing = await LeetCodeActivity.find_one(
        LeetCodeActivity.user_id == uid,
        LeetCodeActivity.activity_date == today,
    )
    if existing:
        existing.total_solved_cumulative = stats.get("All", 0)
        existing.easy_solved = stats.get("Easy", 0)
        existing.medium_solved = stats.get("Medium", 0)
        existing.hard_solved = stats.get("Hard", 0)
        existing.streak_days = streak
        await existing.save()
    else:
        await LeetCodeActivity(
            user_id=uid,
            leetcode_username=leetcode_username,
            activity_date=today,
            total_solved_cumulative=stats.get("All", 0),
            easy_solved=stats.get("Easy", 0),
            medium_solved=stats.get("Medium", 0),
            hard_solved=stats.get("Hard", 0),
            streak_days=streak,
        ).insert()

    log.info("leetcode_sync_complete", user_id=user_id, total=stats.get("All", 0))


# ──────────────────────────── Google Calendar ────────────────────────────

@celery_app.task(name="app.tasks.data_collection.sync_calendar_task", bind=True, max_retries=3)
def sync_calendar_task(self, user_id: str):
    try:
        _run(_sync_calendar(user_id))
    except Exception as exc:
        raise self.retry(exc=exc, countdown=120)


async def _sync_calendar(user_id: str):
    import uuid
    from datetime import datetime
    await _ensure_beanie()

    from app.models.oauth import OAuthAccount, OAuthProvider
    from app.models.activity import CalendarEvent
    from app.core.security import decrypt_secret

    uid = uuid.UUID(user_id)
    account = await OAuthAccount.find_one(
        OAuthAccount.user_id == uid,
        OAuthAccount.provider == OAuthProvider.GOOGLE,
    )
    if not account or not account.access_token_encrypted:
        return

    token = decrypt_secret(account.access_token_encrypted)
    today = date.today()
    time_min = f"{today - timedelta(days=30)}T00:00:00Z"
    time_max = f"{today}T23:59:59Z"

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(
            "https://www.googleapis.com/calendar/v3/calendars/primary/events",
            headers={"Authorization": f"Bearer {token}"},
            params={"timeMin": time_min, "timeMax": time_max, "maxResults": 500, "singleEvents": "true"},
        )
    if resp.status_code != 200:
        return

    for item in resp.json().get("items", []):
        start = item.get("start", {})
        end = item.get("end", {})
        start_str = start.get("dateTime") or start.get("date")
        end_str = end.get("dateTime") or end.get("date")
        if not start_str or not end_str:
            continue

        try:
            if "T" in start_str:
                start_dt = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
                end_dt = datetime.fromisoformat(end_str.replace("Z", "+00:00"))
                duration = int((end_dt - start_dt).total_seconds() / 60)
                cal_date = start_dt.date()
            else:
                cal_date = date.fromisoformat(start_str)
                start_dt = datetime.combine(cal_date, datetime.min.time())
                end_dt = start_dt
                duration = 0
        except Exception:
            continue

        title = item.get("summary", "")[:500]
        external_id = item.get("id", "")
        title_lower = title.lower()

        if any(kw in title_lower for kw in ["meeting", "standup", "sync", "call", "interview"]):
            event_type = "meeting"
        elif any(kw in title_lower for kw in ["study", "learn", "course", "read"]):
            event_type = "study"
        elif any(kw in title_lower for kw in ["deep work", "focus", "code", "writing", "build"]):
            event_type = "deep_work"
        else:
            event_type = "other"

        existing = await CalendarEvent.find_one(CalendarEvent.external_id == external_id)
        if not existing:
            await CalendarEvent(
                user_id=uid,
                external_id=external_id,
                title=title,
                event_type=event_type,
                start_time=start_dt,
                end_time=end_dt,
                duration_minutes=duration,
                is_all_day="date" in start,
                calendar_date=cal_date,
            ).insert()

    log.info("calendar_sync_complete", user_id=user_id)


# ──────────────────────────── Bulk sync / cleanup ────────────────────────────

@celery_app.task(name="app.tasks.data_collection.sync_all_users")
def sync_all_users():
    _run(_do_sync_all())


async def _do_sync_all():
    await _ensure_beanie()
    from app.models.oauth import OAuthAccount, OAuthProvider, IntegrationStatus

    accounts = await OAuthAccount.find(OAuthAccount.status == IntegrationStatus.ACTIVE).to_list()
    for account in accounts:
        uid = str(account.user_id)
        if account.provider == OAuthProvider.GITHUB:
            sync_github_task.delay(uid, "")
        elif account.provider == OAuthProvider.GOOGLE:
            sync_calendar_task.delay(uid)


@celery_app.task(name="app.tasks.data_collection.cleanup_expired_sessions")
def cleanup_expired_sessions():
    _run(_do_cleanup())


async def _do_cleanup():
    await _ensure_beanie()
    from app.models.user import UserSession
    await UserSession.find(UserSession.is_active == False).delete()
