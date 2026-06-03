import pytest
from datetime import date
from httpx import AsyncClient


@pytest.mark.asyncio
class TestDashboardOverview:
    async def test_overview_returns_empty_state(self, client: AsyncClient, auth_headers: dict):
        resp = await client.get("/api/v1/dashboard/overview", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "current_scores" in data
        assert "streak_days" in data
        assert "connected_integrations" in data
        assert isinstance(data["connected_integrations"], list)

    async def test_scores_empty_initially(self, client: AsyncClient, auth_headers: dict):
        resp = await client.get("/api/v1/dashboard/scores", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_insights_empty_initially(self, client: AsyncClient, auth_headers: dict):
        resp = await client.get("/api/v1/dashboard/insights", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json() == []


@pytest.mark.asyncio
class TestExpenseTracking:
    async def test_add_expense_success(self, client: AsyncClient, auth_headers: dict):
        resp = await client.post("/api/v1/dashboard/expenses", headers=auth_headers, json={
            "amount": 15.50,
            "currency": "USD",
            "category": "food",
            "description": "Lunch",
            "transaction_date": date.today().isoformat(),
        })
        assert resp.status_code == 201
        assert "id" in resp.json()

    async def test_add_expense_invalid_category(self, client: AsyncClient, auth_headers: dict):
        resp = await client.post("/api/v1/dashboard/expenses", headers=auth_headers, json={
            "amount": 10.0,
            "category": "notacategory",
            "transaction_date": date.today().isoformat(),
        })
        assert resp.status_code in (400, 422)

    async def test_add_expense_negative_amount(self, client: AsyncClient, auth_headers: dict):
        resp = await client.post("/api/v1/dashboard/expenses", headers=auth_headers, json={
            "amount": -50,
            "category": "food",
            "transaction_date": date.today().isoformat(),
        })
        assert resp.status_code == 422


@pytest.mark.asyncio
class TestFitnessTracking:
    async def test_add_fitness_record(self, client: AsyncClient, auth_headers: dict):
        resp = await client.post("/api/v1/dashboard/fitness", headers=auth_headers, json={
            "record_date": date.today().isoformat(),
            "steps": 8500,
            "sleep_hours": 7.5,
            "workout_duration_minutes": 45,
            "workout_type": "running",
        })
        assert resp.status_code == 201

    async def test_fitness_metrics_after_record(self, client: AsyncClient, auth_headers: dict):
        # Add a record first
        await client.post("/api/v1/dashboard/fitness", headers=auth_headers, json={
            "record_date": date.today().isoformat(),
            "steps": 9000,
            "sleep_hours": 8.0,
        })
        resp = await client.get("/api/v1/dashboard/metrics/fitness", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["avg_steps"] > 0
