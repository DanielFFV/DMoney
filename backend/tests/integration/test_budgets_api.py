"""
Tests de integración para la API de presupuestos (Task 2.3).
"""

import pytest
from httpx import AsyncClient


class TestBudgetsAPI:
    """Tests de la API de presupuestos."""

    @pytest.mark.asyncio
    async def test_create_budget_success(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/budgets",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "category": "Alimentación",
                "allocated_amount": 500000,
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["category"] == "Alimentación"
        assert data["allocated_amount"] == 500000
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_budget_validation_error(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/budgets",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "category": "Alimentación",
                "allocated_amount": 0,
            },
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_budget_by_id(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/budgets",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "category": "Alimentación",
                "allocated_amount": 500000,
            },
            headers=auth_headers,
        )
        budget_id = create.json()["id"]

        response = await client.get(
            f"/api/v1/budgets/{budget_id}", headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["id"] == budget_id

    @pytest.mark.asyncio
    async def test_get_budget_not_found(self, client: AsyncClient, auth_headers):
        response = await client.get("/api/v1/budgets/99999", headers=auth_headers)
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_monthly_budgets(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/budgets",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "category": "Alimentación",
                "allocated_amount": 500000,
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/budgets/monthly?year=2025&month=1", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_total_allocated_budget(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/budgets",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "category": "Alimentación",
                "allocated_amount": 500000,
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/budgets/total_allocated?"
            "period_start=2025-01-01&period_end=2025-01-31",
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json() == 500000

    @pytest.mark.asyncio
    async def test_delete_budget(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/budgets",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "category": "Alimentación",
                "allocated_amount": 500000,
            },
            headers=auth_headers,
        )
        budget_id = create.json()["id"]
        response = await client.delete(
            f"/api/v1/budgets/{budget_id}", headers=auth_headers
        )
        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_unauthenticated_request_returns_401(self, client: AsyncClient):
        response = await client.get("/api/v1/budgets/99999")
        assert response.status_code == 401
