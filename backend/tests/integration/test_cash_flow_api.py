"""
Tests de integración para la API de flujo de caja (Task 2.3).
"""

import pytest
from httpx import AsyncClient


class TestCashFlowAPI:
    """Tests de la API de flujo de caja."""

    @pytest.mark.asyncio
    async def test_create_cash_flow_success(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/cash_flow",
            json={
                "projection_date": "2025-01-15",
                "flow_type": "income",
                "category": "Salario",
                "description": "Pago de nómina",
                "amount": 5000000,
                "running_balance": 5000000,
                "is_projected": False,
                "is_confirmed": True,
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["category"] == "Salario"
        assert data["amount"] == 5000000
        assert "id" in data

    @pytest.mark.asyncio
    async def test_get_cash_flow_by_id(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/cash_flow",
            json={
                "projection_date": "2025-01-15",
                "flow_type": "income",
                "category": "Salario",
                "description": "Pago de nómina",
                "amount": 5000000,
                "running_balance": 5000000,
            },
            headers=auth_headers,
        )
        cash_flow_id = create.json()["id"]

        response = await client.get(
            f"/api/v1/cash_flow/{cash_flow_id}", headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["id"] == cash_flow_id

    @pytest.mark.asyncio
    async def test_get_cash_flow_not_found(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/cash_flow/99999", headers=auth_headers
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_monthly_cash_flows(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/cash_flow",
            json={
                "projection_date": "2025-01-15",
                "flow_type": "income",
                "category": "Salario",
                "description": "Pago de nómina",
                "amount": 5000000,
                "running_balance": 5000000,
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/cash_flow/monthly?year=2025&month=1", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_list_cash_flows_by_range(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/cash_flow",
            json={
                "projection_date": "2025-01-15",
                "flow_type": "income",
                "category": "Salario",
                "description": "Pago de nómina",
                "amount": 5000000,
                "running_balance": 5000000,
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/cash_flow?"
            "start_date=2025-01-01&end_date=2025-01-31",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_latest_balance(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/cash_flow",
            json={
                "projection_date": "2025-01-15",
                "flow_type": "income",
                "category": "Salario",
                "description": "Pago de nómina",
                "amount": 5000000,
                "running_balance": 5000000,
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/cash_flow/latest_balance", headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json() == 5000000

    @pytest.mark.asyncio
    async def test_delete_cash_flow(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/cash_flow",
            json={
                "projection_date": "2025-01-15",
                "flow_type": "income",
                "category": "Salario",
                "description": "Pago de nómina",
                "amount": 5000000,
                "running_balance": 5000000,
            },
            headers=auth_headers,
        )
        cash_flow_id = create.json()["id"]
        response = await client.delete(
            f"/api/v1/cash_flow/{cash_flow_id}", headers=auth_headers
        )
        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_unauthenticated_request_returns_401(self, client: AsyncClient):
        response = await client.get("/api/v1/cash_flow/99999")
        assert response.status_code == 401
