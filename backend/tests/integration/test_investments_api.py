"""
Tests de integración para la API de inversiones (Task 2.3).
"""

import pytest
from httpx import AsyncClient


class TestInvestmentsAPI:
    """Tests de la API de inversiones."""

    @pytest.mark.asyncio
    async def test_create_investment_success(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/investments",
            json={
                "name": "CDT Davivienda",
                "institution": "Davivienda",
                "investment_type": "cdt",
                "invested_amount": 10000000,
                "current_value": 10500000,
                "start_date": "2025-01-01",
                "ea_return": "0.09",
                "mv_return": "0.007",
                "is_liquid": False,
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "CDT Davivienda"
        assert data["invested_amount"] == 10000000
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_investment_validation_error(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/investments",
            json={
                "name": "CDT",
                "institution": "Banco",
                "investment_type": "cdt",
                "invested_amount": 0,
                "current_value": 100,
                "start_date": "2025-01-01",
            },
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_investment_by_id(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/investments",
            json={
                "name": "CDT",
                "institution": "Banco",
                "investment_type": "cdt",
                "invested_amount": 10000000,
                "current_value": 10500000,
                "start_date": "2025-01-01",
            },
            headers=auth_headers,
        )
        investment_id = create.json()["id"]

        response = await client.get(
            f"/api/v1/investments/{investment_id}", headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["id"] == investment_id

    @pytest.mark.asyncio
    async def test_get_investment_not_found(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/investments/99999", headers=auth_headers
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_total_investment_value(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/investments",
            json={
                "name": "CDT",
                "institution": "Banco",
                "investment_type": "cdt",
                "invested_amount": 10000000,
                "current_value": 10500000,
                "start_date": "2025-01-01",
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/investments/total_value", headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json() == 10500000

    @pytest.mark.asyncio
    async def test_delete_investment(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/investments",
            json={
                "name": "CDT",
                "institution": "Banco",
                "investment_type": "cdt",
                "invested_amount": 10000000,
                "current_value": 10500000,
                "start_date": "2025-01-01",
            },
            headers=auth_headers,
        )
        investment_id = create.json()["id"]
        response = await client.delete(
            f"/api/v1/investments/{investment_id}", headers=auth_headers
        )
        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_unauthenticated_request_returns_401(self, client: AsyncClient):
        response = await client.get("/api/v1/investments/99999")
        assert response.status_code == 401
