"""
Tests de integración para la API de gastos (Task 2.3).
"""

import pytest
from httpx import AsyncClient


class TestExpensesAPI:
    """Tests de la API de gastos."""

    @pytest.mark.asyncio
    async def test_create_expense_success(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/expenses",
            json={
                "category": "Alimentación",
                "amount": 120000,
                "description": "Supermercado",
                "date": "2025-01-10",
                "merchant": "Exito",
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["category"] == "Alimentación"
        assert data["amount"] == 120000
        assert data["merchant"] == "Exito"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_expense_validation_error(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/expenses",
            json={
                "category": "Alimentación",
                "amount": -5000,
                "description": "Supermercado",
                "date": "2025-01-10",
                "merchant": "Exito",
            },
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_expense_by_id(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/expenses",
            json={
                "category": "Alimentación",
                "amount": 120000,
                "description": "Supermercado",
                "date": "2025-01-10",
                "merchant": "Exito",
            },
            headers=auth_headers,
        )
        expense_id = create.json()["id"]

        response = await client.get(
            f"/api/v1/expenses/{expense_id}", headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["id"] == expense_id

    @pytest.mark.asyncio
    async def test_get_expense_not_found(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/expenses/99999", headers=auth_headers
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_monthly_expenses(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/expenses",
            json={
                "category": "Alimentación",
                "amount": 120000,
                "description": "Supermercado",
                "date": "2025-01-10",
                "merchant": "Exito",
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/expenses/monthly?year=2025&month=1", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["amount"] == 120000

    @pytest.mark.asyncio
    async def test_update_expense(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/expenses",
            json={
                "category": "Alimentación",
                "amount": 120000,
                "description": "Supermercado",
                "date": "2025-01-10",
                "merchant": "Exito",
            },
            headers=auth_headers,
        )
        expense_id = create.json()["id"]

        response = await client.patch(
            f"/api/v1/expenses/{expense_id}",
            json={"amount": 150000},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["amount"] == 150000

    @pytest.mark.asyncio
    async def test_delete_expense(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/expenses",
            json={
                "category": "Alimentación",
                "amount": 120000,
                "description": "Supermercado",
                "date": "2025-01-10",
                "merchant": "Exito",
            },
            headers=auth_headers,
        )
        expense_id = create.json()["id"]

        response = await client.delete(
            f"/api/v1/expenses/{expense_id}", headers=auth_headers
        )
        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_expense_not_found(self, client: AsyncClient, auth_headers):
        response = await client.delete(
            "/api/v1/expenses/99999", headers=auth_headers
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_total_expense(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/expenses",
            json={
                "category": "Alimentación",
                "amount": 120000,
                "description": "Supermercado",
                "date": "2025-01-10",
                "merchant": "Exito",
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/expenses/total?start_date=2025-01-01&end_date=2025-01-31",
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json() == 120000

    @pytest.mark.asyncio
    async def test_unauthenticated_request_returns_401(self, client: AsyncClient):
        response = await client.get("/api/v1/expenses/99999")
        assert response.status_code == 401
