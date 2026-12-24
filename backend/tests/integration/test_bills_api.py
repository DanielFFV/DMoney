"""
Tests de integración para la API de facturas (Task 2.3).
"""

import pytest
from httpx import AsyncClient


class TestBillsAPI:
    """Tests de la API de facturas."""

    @pytest.mark.asyncio
    async def test_create_bill_success(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/bills",
            json={
                "name": "Energía EMCALI",
                "provider": "Emcali",
                "bill_type": "servicio_publico",
                "amount": 180000,
                "billing_cycle_start": "2025-01-01",
                "billing_cycle_end": "2025-01-31",
                "due_date": "2027-01-10",
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Energía EMCALI"
        assert data["amount"] == 180000
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_bill_validation_error(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/bills",
            json={
                "name": "Energía",
                "provider": "Emcali",
                "bill_type": "servicio_publico",
                "amount": -100,
                "billing_cycle_start": "2025-01-01",
                "billing_cycle_end": "2025-01-31",
                "due_date": "2027-01-10",
            },
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_bill_by_id(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/bills",
            json={
                "name": "Energía",
                "provider": "Emcali",
                "bill_type": "servicio_publico",
                "amount": 180000,
                "billing_cycle_start": "2025-01-01",
                "billing_cycle_end": "2025-01-31",
                "due_date": "2027-01-10",
            },
            headers=auth_headers,
        )
        bill_id = create.json()["id"]

        response = await client.get(f"/api/v1/bills/{bill_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["id"] == bill_id

    @pytest.mark.asyncio
    async def test_get_bill_not_found(self, client: AsyncClient, auth_headers):
        response = await client.get("/api/v1/bills/99999", headers=auth_headers)
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_upcoming_bills(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/bills",
            json={
                "name": "Energía",
                "provider": "Emcali",
                "bill_type": "servicio_publico",
                "amount": 180000,
                "billing_cycle_start": "2025-01-01",
                "billing_cycle_end": "2025-01-31",
                "due_date": "2027-01-10",
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/bills/upcoming?days=60", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_total_due(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/bills",
            json={
                "name": "Energía",
                "provider": "Emcali",
                "bill_type": "servicio_publico",
                "amount": 180000,
                "billing_cycle_start": "2025-01-01",
                "billing_cycle_end": "2025-01-31",
                "due_date": "2027-01-10",
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/bills/total_due?"
            "start_date=2027-01-01&end_date=2027-01-31",
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json() == 180000

    @pytest.mark.asyncio
    async def test_delete_bill(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/bills",
            json={
                "name": "Energía",
                "provider": "Emcali",
                "bill_type": "servicio_publico",
                "amount": 180000,
                "billing_cycle_start": "2025-01-01",
                "billing_cycle_end": "2025-01-31",
                "due_date": "2027-01-10",
            },
            headers=auth_headers,
        )
        bill_id = create.json()["id"]
        response = await client.delete(f"/api/v1/bills/{bill_id}", headers=auth_headers)
        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_unauthenticated_request_returns_401(self, client: AsyncClient):
        response = await client.get("/api/v1/bills/99999")
        assert response.status_code == 401
