"""
Pruebas de control de acceso entre cuentas (Task 2.6).

Verifica que el usuario A no puede leer ni escribir recursos del usuario B,
ni viceversa. Cada recurso propio debe seguir siendo accesible (200) para su
dueño y no accesible (404) para cualquier otro usuario.
"""

import pytest
from httpx import AsyncClient

# Rutas de los endpoints de un solo recurso (GET / PATCH / DELETE por ID).
RESOURCE_ENDPOINTS = {
    "incomes": "/api/v1/incomes",
    "expenses": "/api/v1/expenses",
    "debts": "/api/v1/debts",
    "investments": "/api/v1/investments",
    "bills": "/api/v1/bills",
    "payslips": "/api/v1/payslips",
    "budgets": "/api/v1/budgets",
}


@pytest.fixture
async def income_a(client_a: AsyncClient) -> dict:
    resp = await client_a.post(
        "/api/v1/incomes",
        json={
            "category": "Salario",
            "amount": 5000000,
            "description": "",
            "date": "2025-01-15",
            "source": "Empleador A",
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def income_b(client_b: AsyncClient) -> dict:
    resp = await client_b.post(
        "/api/v1/incomes",
        json={
            "category": "Salario",
            "amount": 6000000,
            "description": "",
            "date": "2025-01-15",
            "source": "Empleador B",
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def expense_a(client_a: AsyncClient) -> dict:
    resp = await client_a.post(
        "/api/v1/expenses",
        json={
            "category": "Alimentación",
            "amount": 120000,
            "description": "",
            "date": "2025-01-15",
            "merchant": "Supermercado A",
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def expense_b(client_b: AsyncClient) -> dict:
    resp = await client_b.post(
        "/api/v1/expenses",
        json={
            "category": "Alimentación",
            "amount": 150000,
            "description": "",
            "date": "2025-01-15",
            "merchant": "Supermercado B",
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def debt_a(client_a: AsyncClient) -> dict:
    resp = await client_a.post(
        "/api/v1/debts",
        json={
            "name": "Tarjeta A",
            "institution": "Banco A",
            "debt_type": "tarjeta_credito",
            "original_amount": 1000000,
            "current_balance": 800000,
            "ea_rate": "0.25",
            "mv_rate": "0.02",
            "daily_rate": "0.0007",
            "start_date": "2025-01-01",
            "due_date": "2025-02-01",
            "next_payment_date": "2025-02-01",
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def debt_b(client_b: AsyncClient) -> dict:
    resp = await client_b.post(
        "/api/v1/debts",
        json={
            "name": "Tarjeta B",
            "institution": "Banco B",
            "debt_type": "tarjeta_credito",
            "original_amount": 1000000,
            "current_balance": 800000,
            "ea_rate": "0.25",
            "mv_rate": "0.02",
            "daily_rate": "0.0007",
            "start_date": "2025-01-01",
            "due_date": "2025-02-01",
            "next_payment_date": "2025-02-01",
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def investment_a(client_a: AsyncClient) -> dict:
    resp = await client_a.post(
        "/api/v1/investments",
        json={
            "name": "Bolsillo A",
            "institution": "Entidad A",
            "investment_type": "ahorro",
            "invested_amount": 1000000,
            "current_value": 1000000,
            "start_date": "2025-01-01",
            "is_liquid": True,
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def investment_b(client_b: AsyncClient) -> dict:
    resp = await client_b.post(
        "/api/v1/investments",
        json={
            "name": "Bolsillo B",
            "institution": "Entidad B",
            "investment_type": "ahorro",
            "invested_amount": 1000000,
            "current_value": 1000000,
            "start_date": "2025-01-01",
            "is_liquid": True,
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def bill_a(client_a: AsyncClient) -> dict:
    resp = await client_a.post(
        "/api/v1/bills",
        json={
            "name": "Factura A",
            "provider": "Proveedor A",
            "bill_type": "servicio_publico",
            "amount": 200000,
            "billing_cycle_start": "2025-01-01",
            "billing_cycle_end": "2025-01-31",
            "due_date": "2025-02-05",
            "frequency": "monthly",
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def bill_b(client_b: AsyncClient) -> dict:
    resp = await client_b.post(
        "/api/v1/bills",
        json={
            "name": "Factura B",
            "provider": "Proveedor B",
            "bill_type": "servicio_publico",
            "amount": 200000,
            "billing_cycle_start": "2025-01-01",
            "billing_cycle_end": "2025-01-31",
            "due_date": "2025-02-05",
            "frequency": "monthly",
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def payslip_a(client_a: AsyncClient) -> dict:
    resp = await client_a.post(
        "/api/v1/payslips",
        json={
            "period_start": "2025-01-01",
            "period_end": "2025-01-31",
            "payment_date": "2025-02-05",
            "employer_name": "Empresa A",
            "basic_salary": 1300000,
            "transport_allowance": 150000,
            "total_earnings": 1450000,
            "health_contribution": 117000,
            "pension_contribution": 117000,
            "total_deductions": 234000,
            "net_payment": 1216000,
            "smmlv_value": 1300000,
            "aux_transporte_value": 150000,
            "uvt_value": 47000,
            "days_worked": 30,
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def payslip_b(client_b: AsyncClient) -> dict:
    resp = await client_b.post(
        "/api/v1/payslips",
        json={
            "period_start": "2025-01-01",
            "period_end": "2025-01-31",
            "payment_date": "2025-02-05",
            "employer_name": "Empresa B",
            "basic_salary": 1300000,
            "transport_allowance": 150000,
            "total_earnings": 1450000,
            "health_contribution": 117000,
            "pension_contribution": 117000,
            "total_deductions": 234000,
            "net_payment": 1216000,
            "smmlv_value": 1300000,
            "aux_transporte_value": 150000,
            "uvt_value": 47000,
            "days_worked": 30,
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def budget_a(client_a: AsyncClient) -> dict:
    resp = await client_a.post(
        "/api/v1/budgets",
        json={
            "period_start": "2025-01-01",
            "period_end": "2025-01-31",
            "category": "Alimentación",
            "allocated_amount": 500000,
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def budget_b(client_b: AsyncClient) -> dict:
    resp = await client_b.post(
        "/api/v1/budgets",
        json={
            "period_start": "2025-01-01",
            "period_end": "2025-01-31",
            "category": "Alimentación",
            "allocated_amount": 500000,
        },
    )
    assert resp.status_code == 201
    return resp.json()


class TestCrossAccountRead:
    """GET /{id}: el usuario A no debe leer recursos del usuario B."""

    @pytest.mark.asyncio
    async def test_user_a_cannot_read_user_b_income(
        self, client_a: AsyncClient, income_b: dict
    ):
        resp = await client_a.get(f"/api/v1/incomes/{income_b['id']}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_user_a_can_read_own_income(
        self, client_a: AsyncClient, income_a: dict
    ):
        resp = await client_a.get(f"/api/v1/incomes/{income_a['id']}")
        assert resp.status_code == 200
        assert resp.json()["id"] == income_a["id"]

    @pytest.mark.asyncio
    async def test_user_b_cannot_read_user_a_income(
        self, client_b: AsyncClient, income_a: dict
    ):
        resp = await client_b.get(f"/api/v1/incomes/{income_a['id']}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_user_a_cannot_read_user_b_expense(
        self, client_a: AsyncClient, expense_b: dict
    ):
        resp = await client_a.get(f"/api/v1/expenses/{expense_b['id']}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_user_a_cannot_read_user_b_debt(
        self, client_a: AsyncClient, debt_b: dict
    ):
        resp = await client_a.get(f"/api/v1/debts/{debt_b['id']}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_user_a_cannot_read_user_b_investment(
        self, client_a: AsyncClient, investment_b: dict
    ):
        resp = await client_a.get(f"/api/v1/investments/{investment_b['id']}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_user_a_cannot_read_user_b_bill(
        self, client_a: AsyncClient, bill_b: dict
    ):
        resp = await client_a.get(f"/api/v1/bills/{bill_b['id']}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_user_a_cannot_read_user_b_payslip(
        self, client_a: AsyncClient, payslip_b: dict
    ):
        resp = await client_a.get(f"/api/v1/payslips/{payslip_b['id']}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_user_a_cannot_read_user_b_budget(
        self, client_a: AsyncClient, budget_b: dict
    ):
        resp = await client_a.get(f"/api/v1/budgets/{budget_b['id']}")
        assert resp.status_code == 404


class TestCrossAccountWrite:
    """PATCH /{id} y DELETE /{id}: el usuario A no debe modificar recursos de B."""

    @pytest.mark.asyncio
    async def test_user_a_cannot_update_user_b_income(
        self, client_a: AsyncClient, income_b: dict
    ):
        resp = await client_a.patch(
            f"/api/v1/incomes/{income_b['id']}",
            json={"amount": 99999999},
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_user_a_can_update_own_income(
        self, client_a: AsyncClient, income_a: dict
    ):
        resp = await client_a.patch(
            f"/api/v1/incomes/{income_a['id']}",
            json={"amount": 5500000},
        )
        assert resp.status_code == 200
        assert resp.json()["amount"] == 5500000

    @pytest.mark.asyncio
    async def test_user_a_cannot_delete_user_b_income(
        self, client_a: AsyncClient, client_b: AsyncClient, income_b: dict
    ):
        resp = await client_a.delete(f"/api/v1/incomes/{income_b['id']}")
        assert resp.status_code == 404
        # El recurso de B sigue existiendo para B
        get_resp = await client_b.get(f"/api/v1/incomes/{income_b['id']}")
        assert get_resp.status_code == 200

    @pytest.mark.asyncio
    async def test_user_a_cannot_update_user_b_expense(
        self, client_a: AsyncClient, expense_b: dict
    ):
        resp = await client_a.patch(
            f"/api/v1/expenses/{expense_b['id']}",
            json={"amount": 99999999},
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_user_a_cannot_delete_user_b_debt(
        self, client_a: AsyncClient, debt_b: dict
    ):
        resp = await client_a.delete(f"/api/v1/debts/{debt_b['id']}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_user_a_cannot_update_user_b_investment(
        self, client_a: AsyncClient, investment_b: dict
    ):
        resp = await client_a.patch(
            f"/api/v1/investments/{investment_b['id']}",
            json={"current_value": 99999999},
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_user_a_cannot_delete_user_b_bill(
        self, client_a: AsyncClient, bill_b: dict
    ):
        resp = await client_a.delete(f"/api/v1/bills/{bill_b['id']}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_user_a_cannot_update_user_b_payslip(
        self, client_a: AsyncClient, payslip_b: dict
    ):
        resp = await client_a.patch(
            f"/api/v1/payslips/{payslip_b['id']}",
            json={"employer_name": "Modificado"},
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_user_a_cannot_delete_user_b_budget(
        self, client_a: AsyncClient, budget_b: dict
    ):
        resp = await client_a.delete(f"/api/v1/budgets/{budget_b['id']}")
        assert resp.status_code == 404
