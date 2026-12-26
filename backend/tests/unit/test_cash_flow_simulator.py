"""
Tests for Cash flow projection + purchase simulator (Task 5.3).

TDD: these tests fail before the service methods are implemented and pass
afterwards.  They exercise behaviour through the real SQL repositories
(an in-memory SQLite database), not through mocks.

Covered interfaces:
- CashFlowService.cash_flow_projection(user_id, year, month, payday) -> dict
- SimulatorService.simulate_purchase(user_id, amount, category, month, year) -> dict
"""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.protocols import (
    BillRepository,
    CashFlowRepository,
    DebtRepository,
    ExpenseRepository,
    IncomeRepository,
    PayslipRepository,
)
from app.repositories.sql_bill_repo import SQLBillRepo
from app.repositories.sql_cash_flow_repo import SQLCashFlowRepo
from app.repositories.sql_debt_repo import SQLDebtRepo
from app.repositories.sql_expense_repo import SQLExpenseRepo
from app.repositories.sql_income_repo import SQLIncomeRepo
from app.repositories.sql_payslip_repo import SQLPayslipRepo
from app.services.cash_flow_service import CashFlowService
from app.services.simulator_service import SimulatorService

USER_ID = 1
YEAR = 2025
MONTH = 1
PAYDAY = 25


class _Repos:
    """Agrupa todos los repositorios sobre una misma sesión de prueba."""

    def __init__(self, session: AsyncSession) -> None:
        self.cash_flow: CashFlowRepository = SQLCashFlowRepo(session)
        self.income: IncomeRepository = SQLIncomeRepo(session)
        self.expense: ExpenseRepository = SQLExpenseRepo(session)
        self.debt: DebtRepository = SQLDebtRepo(session)
        self.bill: BillRepository = SQLBillRepo(session)
        self.payslip: PayslipRepository = SQLPayslipRepo(session)

    def cash_flow_service(self) -> CashFlowService:
        return CashFlowService(
            repo=self.cash_flow,
            income_repo=self.income,
            expense_repo=self.expense,
            debt_repo=self.debt,
            bill_repo=self.bill,
            payslip_repo=self.payslip,
        )

    def simulator_service(self) -> SimulatorService:
        return SimulatorService(
            cash_flow_service=self.cash_flow_service(),
        )


async def _add_income(repos: _Repos, day: int = 10, amount: int = 2_000_000) -> None:
    await repos.income.add(
        user_id=USER_ID,
        category="Freelance",
        amount=amount,
        description=f"Freelance {YEAR}-{MONTH:02d}",
        date=date(YEAR, MONTH, day),
        source="Cliente XYZ",
    )


async def _add_expense(repos: _Repos, day: int = 5, amount: int = 800_000) -> None:
    await repos.expense.add(
        user_id=USER_ID,
        category="Alimentación",
        amount=amount,
        description="Supermercado",
        date=date(YEAR, MONTH, day),
        merchant="Éxito",
    )


async def _add_debt(repos: _Repos, balance: int = 5_000_000, installment: int = 500_000) -> None:
    await repos.debt.add(
        user_id=USER_ID,
        name="Tarjeta Davivienda",
        institution="Davivienda",
        debt_type="credit_card",
        original_amount=balance,
        current_balance=balance,
        ea_rate=Decimal("0.32"),
        mv_rate=Decimal("0.0235"),
        daily_rate=Decimal("0.00077"),
        start_date=date(2024, 1, 1),
        due_date=date(YEAR, MONTH, 15),
        next_payment_date=date(YEAR, MONTH, 15),
        installment_amount=installment,
    )


async def _add_bill(
    repos: _Repos, day: int = 10, amount: int = 120_000, paid: bool = False
) -> None:
    bill = await repos.bill.add(
        user_id=USER_ID,
        name="Internet Claro",
        provider="Claro",
        bill_type="internet",
        amount=amount,
        billing_cycle_start=date(YEAR, MONTH, 1),
        billing_cycle_end=date(YEAR, MONTH, 31),
        due_date=date(YEAR, MONTH, day),
        frequency="monthly",
    )
    if paid:
        await repos.bill.update(bill.id, is_paid=True)


async def _add_payslip(repos: _Repos, net_payment: int = 3_000_000) -> None:
    await repos.payslip.add(
        user_id=USER_ID,
        period_start=date(YEAR, MONTH, 1),
        period_end=date(YEAR, MONTH, 31),
        payment_date=date(YEAR, MONTH, PAYDAY),
        employer_name="Empresa ABC",
        basic_salary=3_000_000,
        transport_allowance=162_000,
        total_earnings=3_162_000,
        health_contribution=120_000,
        pension_contribution=120_000,
        total_deductions=240_000,
        net_payment=net_payment,
        smmlv_value=1_300_000,
        aux_transporte_value=162_000,
        uvt_value=47_065,
        days_worked=30,
        validation_status="verified",
    )


# ── cash_flow_projection ─────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_cash_flow_projection_empty_month_returns_zeroes(
    session: AsyncSession,
) -> None:
    """Sin ningún ingreso/gasto/deuda/factura → todos los totales en cero."""
    repos = _Repos(session)
    service = repos.cash_flow_service()

    projection = await service.cash_flow_projection(USER_ID, MONTH, YEAR, PAYDAY)

    assert projection["user_id"] == USER_ID
    assert projection["year"] == YEAR
    assert projection["month"] == MONTH
    assert projection["payday"] == PAYDAY
    assert projection["starting_balance"] == 0
    assert projection["total_income"] == 0
    assert projection["total_expenses"] == 0
    assert projection["total_debt_payments"] == 0
    assert projection["total_bills"] == 0
    assert projection["ending_balance"] == 0
    assert projection["free_cash"] == 0
    assert projection["flows"] == []


@pytest.mark.asyncio
async def test_cash_flow_projection_with_income_and_expenses(
    session: AsyncSession,
) -> None:
    """Ingresos y gastos se reflejan en los totales y el balance final."""
    repos = _Repos(session)
    service = repos.cash_flow_service()
    await _add_payslip(repos, net_payment=3_000_000)
    await _add_income(repos, amount=1_000_000)
    await _add_expense(repos, amount=800_000)

    projection = await service.cash_flow_projection(USER_ID, MONTH, YEAR, PAYDAY)

    assert projection["total_income"] == 4_000_000
    assert projection["total_expenses"] == 800_000
    assert projection["ending_balance"] == 3_200_000
    assert projection["free_cash"] == 3_200_000


@pytest.mark.asyncio
async def test_cash_flow_projection_subtracts_debts_and_bills(
    session: AsyncSession,
) -> None:
    """Deudas y facturas no pagadas se restan del balance."""
    repos = _Repos(session)
    service = repos.cash_flow_service()
    await _add_payslip(repos, net_payment=5_000_000)
    await _add_debt(repos, balance=2_000_000, installment=400_000)
    await _add_bill(repos, amount=150_000, paid=False)

    projection = await service.cash_flow_projection(USER_ID, MONTH, YEAR, PAYDAY)

    assert projection["total_debt_payments"] == 400_000
    assert projection["total_bills"] == 150_000
    assert projection["ending_balance"] == 4_450_000
    assert projection["free_cash"] == 4_450_000


@pytest.mark.asyncio
async def test_cash_flow_projection_paid_bill_not_subtracted(
    session: AsyncSession,
) -> None:
    """Una factura ya pagada no se resta del balance proyectado."""
    repos = _Repos(session)
    service = repos.cash_flow_service()
    await _add_payslip(repos, net_payment=5_000_000)
    await _add_bill(repos, amount=150_000, paid=True)

    projection = await service.cash_flow_projection(USER_ID, MONTH, YEAR, PAYDAY)

    assert projection["total_bills"] == 0
    assert projection["ending_balance"] == 5_000_000


@pytest.mark.asyncio
async def test_cash_flow_projection_flows_are_day_by_day(
    session: AsyncSession,
) -> None:
    """Cada día del mes tiene su propio flujo con running balance acumulado."""
    repos = _Repos(session)
    service = repos.cash_flow_service()
    await _add_payslip(repos, net_payment=3_000_000)
    await _add_expense(repos, day=5, amount=500_000)
    await _add_expense(repos, day=20, amount=300_000)

    projection = await service.cash_flow_projection(USER_ID, MONTH, YEAR, PAYDAY)

    flows = projection["flows"]
    assert len(flows) == 3  # solo días con movimiento: gasto día 5, gasto día 20, nómina día 25

    # Día 5: gasto de 500.000 (antes del pago de la nómina, saldo negativo)
    day5 = flows_on_day(projection, 5)
    assert day5 is not None
    assert day5["day"] == 5
    assert day5["expenses"] == 500_000
    assert day5["running_balance"] == -500_000  # 0 - 500.000

    # Día 20: gasto de 300.000 (running balance acumulado, aún antes del pago)
    day20 = flows_on_day(projection, 20)
    assert day20 is not None
    assert day20["day"] == 20
    assert day20["expenses"] == 300_000
    assert day20["running_balance"] == -800_000  # -500.000 - 300.000


@pytest.mark.asyncio
async def test_cash_flow_projection_income_arrives_on_payday(
    session: AsyncSession,
) -> None:
    """El salario de la nómina llega en la fecha de pago (payday)."""
    repos = _Repos(session)
    service = repos.cash_flow_service()
    await _add_payslip(repos, net_payment=3_000_000)

    projection = await service.cash_flow_projection(USER_ID, MONTH, YEAR, PAYDAY)

    payday_flow = flows_on_day(projection, PAYDAY)
    assert payday_flow is not None
    assert payday_flow["income"] == 3_000_000


# ── simulate_purchase ────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_simulate_purchase_affordable(
    session: AsyncSession,
) -> None:
    """Compra menor al free cash → affordable=True."""
    repos = _Repos(session)
    service = repos.simulator_service()
    await _add_payslip(repos, net_payment=5_000_000)

    result = await service.simulate_purchase(USER_ID, 1_000_000, "Ocio", MONTH, YEAR)

    assert result["affordable"] is True
    assert result["amount"] == 1_000_000
    assert result["category"] == "Ocio"
    assert result["free_cash_before"] == 5_000_000
    assert result["free_cash_after"] == 4_000_000
    assert result["can_proceed"] is True


@pytest.mark.asyncio
async def test_simulate_purchase_not_affordable(
    session: AsyncSession,
) -> None:
    """Compra mayor al free cash → affordable=False."""
    repos = _Repos(session)
    service = repos.simulator_service()
    await _add_payslip(repos, net_payment=1_000_000)

    result = await service.simulate_purchase(USER_ID, 2_000_000, "Ocio", MONTH, YEAR)

    assert result["affordable"] is False
    assert result["can_proceed"] is False


@pytest.mark.asyncio
async def test_simulate_purchase_exact_free_cash_is_affordable(
    session: AsyncSession,
) -> None:
    """Compra igual al free cash → affordable=True (no estrictamente menor)."""
    repos = _Repos(session)
    service = repos.simulator_service()
    await _add_payslip(repos, net_payment=2_000_000)

    result = await service.simulate_purchase(USER_ID, 2_000_000, "Ocio", MONTH, YEAR)

    assert result["affordable"] is True
    assert result["free_cash_after"] == 0


@pytest.mark.asyncio
async def test_simulate_purchase_negative_amount_raises(
    session: AsyncSession,
) -> None:
    """Monto no positivo lanza ValueError."""
    repos = _Repos(session)
    service = repos.simulator_service()

    with pytest.raises(ValueError, match="amount must be positive"):
        await service.simulate_purchase(USER_ID, 0, "Ocio", MONTH, YEAR)

    with pytest.raises(ValueError, match="amount must be positive"):
        await service.simulate_purchase(USER_ID, -100, "Ocio", MONTH, YEAR)


@pytest.mark.asyncio
async def test_simulate_purchase_empty_category_raises(
    session: AsyncSession,
) -> None:
    """Categoría vacía lanza ValueError."""
    repos = _Repos(session)
    service = repos.simulator_service()
    await _add_payslip(repos, net_payment=5_000_000)

    with pytest.raises(ValueError, match="category is required"):
        await service.simulate_purchase(USER_ID, 1_000_000, "", MONTH, YEAR)


@pytest.mark.asyncio
async def test_simulate_purchase_high_purchase_warning(
    session: AsyncSession,
) -> None:
    """Compra superior al umbral genera advertencia de high_purchase."""
    repos = _Repos(session)
    service = repos.simulator_service()
    await _add_payslip(repos, net_payment=10_000_000)

    result = await service.simulate_purchase(USER_ID, 600_000, "Electrónica", MONTH, YEAR)

    assert result["affordable"] is True
    high_purchase = [w for w in result["warnings"] if w["kind"] == "high_purchase"]
    assert len(high_purchase) == 1
    assert high_purchase[0]["status"] == "WARNING"


@pytest.mark.asyncio
async def test_simulate_purchase_no_warnings_when_safe(
    session: AsyncSession,
) -> None:
    """Compra pequeña y sin presupuesto → sin advertencias."""
    repos = _Repos(session)
    service = repos.simulator_service()
    await _add_payslip(repos, net_payment=5_000_000)

    result = await service.simulate_purchase(USER_ID, 50_000, "Ocio", MONTH, YEAR)

    assert result["affordable"] is True
    assert result["warnings"] == []


def flows_on_day(projection: dict, day: int) -> dict | None:
    """Devuelve el flujo del día indicado, o None si no existe."""
    for flow in projection["flows"]:
        if flow["day"] == day:
            return flow
    return None
