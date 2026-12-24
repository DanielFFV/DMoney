"""
Tests de integración para la API de avalanche (Task 2.3).
"""

import pytest
from httpx import AsyncClient


class TestAvalancheAPI:
    """Tests de la API de estrategia avalanche."""

    @pytest.mark.asyncio
    async def test_analyze_avalanche(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/avalanche/analyze",
            json={
                "debts": [
                    {
                        "name": "Tarjeta A",
                        "current_balance": 3000000,
                        "ea_rate": "0.28",
                        "mv_rate": "0.021",
                        "monthly_payment": 200000,
                    },
                    {
                        "name": "Tarjeta B",
                        "current_balance": 1500000,
                        "ea_rate": "0.22",
                        "mv_rate": "0.017",
                        "monthly_payment": 150000,
                    },
                ],
                "extra_monthly": 500000,
            },
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)

    @pytest.mark.asyncio
    async def test_next_avalanche_action(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/avalanche/next_action",
            json={
                "debts": [
                    {
                        "name": "Tarjeta A",
                        "current_balance": 3000000,
                        "ea_rate": "0.28",
                        "mv_rate": "0.021",
                        "monthly_payment": 200000,
                    },
                ],
                "extra_monthly": 500000,
            },
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)

    @pytest.mark.asyncio
    async def test_analyze_avalanche_validation_error(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/avalanche/analyze",
            json={
                "debts": [],
                "extra_monthly": 500000,
            },
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_unauthenticated_request_returns_401(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/avalanche/analyze",
            json={
                "debts": [
                    {
                        "name": "Tarjeta A",
                        "current_balance": 3000000,
                        "ea_rate": "0.28",
                        "mv_rate": "0.021",
                        "monthly_payment": 200000,
                    }
                ],
                "extra_monthly": 500000,
            },
        )
        assert response.status_code == 401
