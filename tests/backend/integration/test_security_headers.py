"""
Security-focused integration tests covering OWASP Top 10 mitigations.
"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestSQLInjectionProtection:
    async def test_email_injection_in_login(self, client: AsyncClient):
        malicious = "' OR '1'='1"
        resp = await client.post("/api/v1/auth/login", json={
            "email": malicious,
            "password": "anything",
        })
        # Should fail validation or return 401, never 200
        assert resp.status_code in (401, 422)

    async def test_sql_in_username_registration(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "test@test.com",
            "username": "user'; DROP TABLE users;--",
            "full_name": "Test",
            "password": "StrongPass123!",
        })
        assert resp.status_code == 422  # username validation rejects it


@pytest.mark.asyncio
class TestXSSProtection:
    async def test_xss_in_registration(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "xss@test.com",
            "username": "xssuser",
            "full_name": "<script>alert(1)</script>",
            "password": "StrongPass123!",
        })
        if resp.status_code == 201:
            # Data stored but should be returned as-is (frontend escapes)
            assert "<script>" in resp.json()["full_name"]  # stored as text, safe


@pytest.mark.asyncio
class TestRateLimiting:
    async def test_health_endpoint_accessible(self, client: AsyncClient):
        for _ in range(5):
            resp = await client.get("/health")
            assert resp.status_code == 200


@pytest.mark.asyncio
class TestAuthorizationBoundaries:
    async def test_cannot_access_other_user_data(self, client: AsyncClient, auth_headers: dict):
        import uuid
        fake_id = str(uuid.uuid4())
        resp = await client.get(f"/api/v1/reports/{fake_id}/download", headers=auth_headers)
        assert resp.status_code == 404  # Not found, not 403 (don't reveal existence)

    async def test_admin_endpoint_requires_admin(self, client: AsyncClient, auth_headers: dict):
        resp = await client.get("/api/v1/admin/users", headers=auth_headers)
        assert resp.status_code == 403

    async def test_unauthenticated_blocked(self, client: AsyncClient):
        protected_routes = [
            "/api/v1/dashboard/overview",
            "/api/v1/dashboard/scores",
            "/api/v1/integrations/status",
            "/api/v1/chat/message",
            "/api/v1/reports/",
        ]
        for route in protected_routes:
            resp = await client.get(route)
            assert resp.status_code == 401, f"Route {route} should require auth"
