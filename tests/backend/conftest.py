import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function", autouse=True)
async def init_test_db():
    """Bootstrap Beanie against an in-memory mongomock database for every test."""
    import mongomock_motor
    from beanie import init_beanie

    from app.models.user import User, UserSession
    from app.models.oauth import OAuthAccount
    from app.models.activity import (
        CalendarEvent, GitHubActivity, LeetCodeActivity,
        ExpenseRecord, FitnessRecord,
    )
    from app.models.scores import UserScore, Insight, Report, AuditLog, Notification

    client = mongomock_motor.AsyncMongoMockClient()
    await init_beanie(
        database=client["test_db"],
        document_models=[
            User, UserSession, OAuthAccount,
            CalendarEvent, GitHubActivity, LeetCodeActivity,
            ExpenseRecord, FitnessRecord,
            UserScore, Insight, Report, AuditLog, Notification,
        ],
    )
    yield
    # Drop all collections after each test for isolation
    db = client["test_db"]
    for col in await db.list_collection_names():
        await db.drop_collection(col)


@pytest_asyncio.fixture(scope="function")
async def client():
    # Patch init_db so the app startup doesn't try to connect to real Mongo
    with patch("app.database.init_db", return_value=None), \
         patch("app.database.close_db", return_value=None):
        from app.main import app
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac


@pytest_asyncio.fixture
async def registered_user(client: AsyncClient):
    resp = await client.post("/api/v1/auth/register", json={
        "email": "test@example.com",
        "username": "testuser",
        "full_name": "Test User",
        "password": "TestPass123!",
    })
    assert resp.status_code == 201
    return resp.json()


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient, registered_user):
    from app.models.user import User
    user = await User.find_one(User.email == "test@example.com")
    user.is_verified = True
    await user.save()

    resp = await client.post("/api/v1/auth/login", json={
        "email": "test@example.com",
        "password": "TestPass123!",
    })
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
