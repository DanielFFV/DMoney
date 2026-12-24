"""
Tests de integración para la API de nóminas (Task 2.3).
"""

import pytest
from httpx import AsyncClient


class TestPayslipsAPI:
    """Tests de la API de nóminas."""

    @pytest.mark.asyncio
    async def test_create_payslip_success(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/payslips",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "payment_date": "2025-01-15",
                "employer_name": "Empresa S.A.S",
                "basic_salary": 1300000,
                "transport_allowance": 162000,
                "total_earnings": 1462000,
                "health_contribution": 104000,
                "pension_contribution": 117000,
                "total_deductions": 221000,
                "net_payment": 1241000,
                "smmlv_value": 1300000,
                "aux_transporte_value": 162000,
                "uvt_value": 49766,
                "days_worked": 30,
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["employer_name"] == "Empresa S.A.S"
        assert data["net_payment"] == 1241000
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_payslip_validation_error(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/payslips",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "payment_date": "2025-01-15",
                "employer_name": "",
                "basic_salary": 1300000,
                "transport_allowance": 162000,
                "total_earnings": 1462000,
                "health_contribution": 104000,
                "pension_contribution": 117000,
                "total_deductions": 221000,
                "net_payment": 1241000,
                "smmlv_value": 1300000,
                "aux_transporte_value": 162000,
                "uvt_value": 49766,
                "days_worked": 30,
            },
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_payslip_by_id(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/payslips",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "payment_date": "2025-01-15",
                "employer_name": "Empresa S.A.S",
                "basic_salary": 1300000,
                "transport_allowance": 162000,
                "total_earnings": 1462000,
                "health_contribution": 104000,
                "pension_contribution": 117000,
                "total_deductions": 221000,
                "net_payment": 1241000,
                "smmlv_value": 1300000,
                "aux_transporte_value": 162000,
                "uvt_value": 49766,
                "days_worked": 30,
            },
            headers=auth_headers,
        )
        payslip_id = create.json()["id"]

        response = await client.get(
            f"/api/v1/payslips/{payslip_id}", headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["id"] == payslip_id

    @pytest.mark.asyncio
    async def test_get_payslip_not_found(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/payslips/99999", headers=auth_headers
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_monthly_payslips(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/payslips",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "payment_date": "2025-01-15",
                "employer_name": "Empresa S.A.S",
                "basic_salary": 1300000,
                "transport_allowance": 162000,
                "total_earnings": 1462000,
                "health_contribution": 104000,
                "pension_contribution": 117000,
                "total_deductions": 221000,
                "net_payment": 1241000,
                "smmlv_value": 1300000,
                "aux_transporte_value": 162000,
                "uvt_value": 49766,
                "days_worked": 30,
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/payslips/monthly?year=2025&month=1", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_total_net_payment(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/payslips",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "payment_date": "2025-01-15",
                "employer_name": "Empresa S.A.S",
                "basic_salary": 1300000,
                "transport_allowance": 162000,
                "total_earnings": 1462000,
                "health_contribution": 104000,
                "pension_contribution": 117000,
                "total_deductions": 221000,
                "net_payment": 1241000,
                "smmlv_value": 1300000,
                "aux_transporte_value": 162000,
                "uvt_value": 49766,
                "days_worked": 30,
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/payslips/total_net?"
            "start_date=2025-01-01&end_date=2025-01-31",
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json() == 1241000

    @pytest.mark.asyncio
    async def test_delete_payslip(self, client: AsyncClient, auth_headers):
        create = await client.post(
            "/api/v1/payslips",
            json={
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
                "payment_date": "2025-01-15",
                "employer_name": "Empresa S.A.S",
                "basic_salary": 1300000,
                "transport_allowance": 162000,
                "total_earnings": 1462000,
                "health_contribution": 104000,
                "pension_contribution": 117000,
                "total_deductions": 221000,
                "net_payment": 1241000,
                "smmlv_value": 1300000,
                "aux_transporte_value": 162000,
                "uvt_value": 49766,
                "days_worked": 30,
            },
            headers=auth_headers,
        )
        payslip_id = create.json()["id"]
        response = await client.delete(
            f"/api/v1/payslips/{payslip_id}", headers=auth_headers
        )
        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_unauthenticated_request_returns_401(self, client: AsyncClient):
        response = await client.get("/api/v1/payslips/99999")
        assert response.status_code == 401
