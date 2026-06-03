from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from app.config import settings

_motor_client: AsyncIOMotorClient | None = None


def get_motor_client() -> AsyncIOMotorClient:
    global _motor_client
    if _motor_client is None:
        _motor_client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=5000,
            maxPoolSize=50,
        )
    return _motor_client


async def init_db() -> None:
    """Call once at app startup to connect Beanie to all document models."""
    from app.models.user import User, UserSession
    from app.models.oauth import OAuthAccount
    from app.models.activity import (
        CalendarEvent, GitHubActivity, LeetCodeActivity,
        ExpenseRecord, FitnessRecord,
    )
    from app.models.scores import UserScore, Insight, Report, AuditLog, Notification

    client = get_motor_client()
    await init_beanie(
        database=client[settings.MONGODB_DB_NAME],
        document_models=[
            User, UserSession, OAuthAccount,
            CalendarEvent, GitHubActivity, LeetCodeActivity,
            ExpenseRecord, FitnessRecord,
            UserScore, Insight, Report, AuditLog, Notification,
        ],
    )


async def close_db() -> None:
    global _motor_client
    if _motor_client is not None:
        _motor_client.close()
        _motor_client = None
