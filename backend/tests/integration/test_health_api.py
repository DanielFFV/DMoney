"""
Tests de integración para la API de salud (Task 2.3).
"""

import pytest
from httpx import AsyncClient


class TestHealthAPI:
    """Tests de la API de salud."""

    @pytest.mark.asyncio
    async def test_health_check(self, client: AsyncClient):
        """GET /health devuelve 200 y estado ok."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
