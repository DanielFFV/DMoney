"""
Tests de integración para la API de ingresos (Task 2.3).
"""

import pytest
from httpx import AsyncClient


class TestIncomesAPI:
    """Tests de la API de ingresos."""

    @pytest.mark.asyncio
    async def test_create_income_success(self, client: AsyncClient, auth_headers):
        """Crear ingreso devuelve 201 y los datos del ingreso."""
        response = await client.post(
            "/api/v1/incomes",
            json={
                "category": "Salario",
                "amount": 5000000,
                "description": "",
                "date": "2025-01-15",
                "source": "Empleador",
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["category"] == "Salario"
        assert data["amount"] == 5000000
        assert data["source"] == "Empleador"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_income_validation_error(self, client: AsyncClient, auth_headers):
        """Monto no positivo devuelve 422 (validación de Pydantic)."""
        response = await client.post(
            "/api/v1/incomes",
            json={
                "category": "Salario",
                "amount": 0,
                "description": "",
                "date": "2025-01-15",
                "source": "Empleador",
            },
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_income_missing_auth(self, client: AsyncClient):
        """Sin token de autenticación devuelve 401."""
        response = await client.post(
            "/api/v1/incomes",
            json={
                "category": "Salario",
                "amount": 5000000,
                "description": "",
                "date": "2025-01-15",
                "source": "Empleador",
            },
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_income_by_id(self, client: AsyncClient, auth_headers):
        """Obtener ingreso por ID devuelve 200."""
        create = await client.post(
            "/api/v1/incomes",
            json={
                "category": "Salario",
                "amount": 5000000,
                "description": "",
                "date": "2025-01-15",
                "source": "Empleador",
            },
            headers=auth_headers,
        )
        income_id = create.json()["id"]

        response = await client.get(
            f"/api/v1/incomes/{income_id}", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == income_id
        assert data["amount"] == 5000000

    @pytest.mark.asyncio
    async def test_get_income_not_found(self, client: AsyncClient, auth_headers):
        """Ingreso inexistente devuelve 404."""
        response = await client.get(
            "/api/v1/incomes/99999", headers=auth_headers
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_monthly_incomes(self, client: AsyncClient, auth_headers):
        """Listar ingresos de un mes devuelve la lista."""
        await client.post(
            "/api/v1/incomes",
            json={
                "category": "Salario",
                "amount": 5000000,
                "description": "",
                "date": "2025-01-15",
                "source": "Empleador",
            },
            headers=auth_headers,
        )

        response = await client.get(
            "/api/v1/incomes/monthly?year=2025&month=1", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["amount"] == 5000000

    @pytest.mark.asyncio
    async def test_update_income(self, client: AsyncClient, auth_headers):
        """Actualizar ingreso devuelve 200 con cambios."""
        create = await client.post(
            "/api/v1/incomes",
            json={
                "category": "Salario",
                "amount": 5000000,
                "description": "",
                "date": "2025-01-15",
                "source": "Empleador",
            },
            headers=auth_headers,
        )
        income_id = create.json()["id"]

        response = await client.patch(
            f"/api/v1/incomes/{income_id}",
            json={"amount": 5500000, "category": "Freelance"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["amount"] == 5500000
        assert data["category"] == "Freelance"

    @pytest.mark.asyncio
    async def test_delete_income(self, client: AsyncClient, auth_headers):
        """Eliminar ingreso devuelve 204."""
        create = await client.post(
            "/api/v1/incomes",
            json={
                "category": "Salario",
                "amount": 5000000,
                "description": "",
                "date": "2025-01-15",
                "source": "Empleador",
            },
            headers=auth_headers,
        )
        income_id = create.json()["id"]

        response = await client.delete(
            f"/api/v1/incomes/{income_id}", headers=auth_headers
        )
        assert response.status_code == 204

        # Ya no existe
        get_resp = await client.get(
            f"/api/v1/incomes/{income_id}", headers=auth_headers
        )
        assert get_resp.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_income_not_found(self, client: AsyncClient, auth_headers):
        """Eliminar ingreso inexistente devuelve 404."""
        response = await client.delete(
            "/api/v1/incomes/99999", headers=auth_headers
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_total_income(self, client: AsyncClient, auth_headers):
        """Suma de ingresos en rango de fechas."""
        await client.post(
            "/api/v1/incomes",
            json={
                "category": "Salario",
                "amount": 5000000,
                "description": "",
                "date": "2025-01-15",
                "source": "Empleador",
            },
            headers=auth_headers,
        )

        response = await client.get(
            "/api/v1/incomes/total?start_date=2025-01-01&end_date=2025-01-31",
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json() == 5000000
