"""
Tests de integración para la API de deudas (Task 2.3).
"""

import pytest
from httpx import AsyncClient


class TestDebtsAPI:
    """Tests de la API de deudas."""

    @pytest.mark.asyncio
    async def test_create_debt_success(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/debts",
            json={
                "name": "Tarjeta Davivienda",
                "institution": "Davivienda",
                "debt_type": "tarjeta_credito",
                "original_amount": 5000000,
                "current_balance": 3000000,
                "ea_rate": "0.28",
                "mv_rate": "0.021",
                "daily_rate": "0.0007",
                "start_date": "2025-01-01",
                "due_date": "2025-02-10",
                "next_payment_date": "2025-02-10",
                "installment_amount": 200000,
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Tarjeta Davivienda"
        assert data["current_balance"] == 3000000
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_debt_validation_error(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/debts",
            json={
                "name": "Tarjeta",
                "institution": "Banco",
                "debt_type": "tarjeta_credito",
                "original_amount": 0,
                "current_balance": 3000000,
                "ea_rate": "0.28",
                "mv_rate": "0.021",
                "daily_rate": "0.0007",
                "start_date": "2025-01-01",
                "due_date": "2025-02-10",
                "next_payment_date": "2025-02-10",
            },
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_debt_by_id(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/debts",
            json={
                "name": "Tarjeta",
                "institution": "Banco",
                "debt_type": "tarjeta_credito",
                "original_amount": 5000000,
                "current_balance": 3000000,
                "ea_rate": "0.28",
                "mv_rate": "0.021",
                "daily_rate": "0.0007",
                "start_date": "2025-01-01",
                "due_date": "2025-02-10",
                "next_payment_date": "2025-02-10",
            },
            headers=auth_headers,
        )
        debt_id = create.json()["id"]

        response = await client.get(f"/api/v1/debts/{debt_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["id"] == debt_id

    @pytest.mark.asyncio
    async def test_get_debt_not_found(self, client: AsyncClient, auth_headers):
        response = await client.get("/api/v1/debts/99999", headers=auth_headers)
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_active_debts(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/debts",
            json={
                "name": "Tarjeta",
                "institution": "Banco",
                "debt_type": "tarjeta_credito",
                "original_amount": 5000000,
                "current_balance": 3000000,
                "ea_rate": "0.28",
                "mv_rate": "0.021",
                "daily_rate": "0.0007",
                "start_date": "2025-01-01",
                "due_date": "2025-02-10",
                "next_payment_date": "2025-02-10",
            },
            headers=auth_headers,
        )
        response = await client.get("/api/v1/debts/active", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_total_debt(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/debts",
            json={
                "name": "Tarjeta",
                "institution": "Banco",
                "debt_type": "tarjeta_credito",
                "original_amount": 5000000,
                "current_balance": 3000000,
                "ea_rate": "0.28",
                "mv_rate": "0.021",
                "daily_rate": "0.0007",
                "start_date": "2025-01-01",
                "due_date": "2025-02-10",
                "next_payment_date": "2025-02-10",
            },
            headers=auth_headers,
        )
        response = await client.get("/api/v1/debts/total", headers=auth_headers)
        assert response.status_code == 200
        assert response.json() == 3000000

    @pytest.mark.asyncio
    async def test_delete_debt(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/debts",
            json={
                "name": "Tarjeta",
                "institution": "Banco",
                "debt_type": "tarjeta_credito",
                "original_amount": 5000000,
                "current_balance": 3000000,
                "ea_rate": "0.28",
                "mv_rate": "0.021",
                "daily_rate": "0.0007",
                "start_date": "2025-01-01",
                "due_date": "2025-02-10",
                "next_payment_date": "2025-02-10",
            },
            headers=auth_headers,
        )
        debt_id = create.json()["id"]
        response = await client.delete(
            f"/api/v1/debts/{debt_id}", headers=auth_headers
        )
        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_unauthenticated_request_returns_401(self, client: AsyncClient):
        response = await client.get("/api/v1/debts/99999")
        assert response.status_code == 401
