"""
Tests de integración para la API de cierre mensual (Task 2.3).
"""

import pytest
from httpx import AsyncClient


class TestMonthCloseAPI:
    """Tests de la API de cierre mensual."""

    @pytest.mark.asyncio
    async def test_create_month_close_success(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/month_close",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "total_income": 5000000,
                "salary_income": 5000000,
                "total_expenses": 3000000,
                "fixed_expenses": 2000000,
                "variable_expenses": 1000000,
                "net_savings": 2000000,
                "savings_rate": "0.40",
                "net_worth": 50000000,
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["total_income"] == 5000000
        assert data["net_savings"] == 2000000
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_month_close_validation_error(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/month_close",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "total_income": -100,
                "net_savings": 2000000,
            },
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_month_close_by_id(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/month_close",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "total_income": 5000000,
                "total_expenses": 3000000,
                "net_savings": 2000000,
                "net_worth": 50000000,
            },
            headers=auth_headers,
        )
        month_close_id = create.json()["id"]

        response = await client.get(
            f"/api/v1/month_close/{month_close_id}", headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["id"] == month_close_id

    @pytest.mark.asyncio
    async def test_get_month_close_not_found(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/month_close/99999", headers=auth_headers
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_month_close_by_period(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/month_close",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "total_income": 5000000,
                "net_savings": 2000000,
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/month_close/by_period?period_start=2025-01-01",
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["period_start"] == "2025-01-01"

    @pytest.mark.asyncio
    async def test_list_recent_month_closes(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/month_close",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "total_income": 5000000,
                "net_savings": 2000000,
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/month_close/recent?limit=5", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_net_worth_history(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/month_close",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "total_income": 5000000,
                "net_worth": 50000000,
                "is_closed": True,
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/month_close/net_worth_history?months=6",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_delete_month_close(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/month_close",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "total_income": 5000000,
                "net_savings": 2000000,
            },
            headers=auth_headers,
        )
        month_close_id = create.json()["id"]
        response = await client.delete(
            f"/api/v1/month_close/{month_close_id}", headers=auth_headers
        )
        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_unauthenticated_request_returns_401(self, client: AsyncClient):
        response = await client.get("/api/v1/month_close/99999")
        assert response.status_code == 401
