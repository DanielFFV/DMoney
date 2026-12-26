"""
Tests for MonthCloseService (Task 5.2: monthly close).

TDD: these tests fail before the service methods are implemented and pass
afterwards.  They exercise behaviour through the real SQL repositories
(an in-memory SQLite database), not through mocks.
"""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.protocols import (
    BillRepository,
    DebtRepository,
    ExpenseRepository,
    IncomeRepository,
    InvestmentRepository,
    MonthCloseRepository,
    PayslipRepository,
)
from app.repositories.sql_bill_repo import SQLBillRepo
from app.repositories.sql_debt_repo import SQLDebtRepo
from app.repositories.sql_expense_repo import SQLExpenseRepo
from app.repositories.sql_income_repo import SQLIncomeRepo
from app.repositories.sql_investment_repo import SQLInvestmentRepo
from app.repositories.sql_month_close_repo import SQLMonthCloseRepo
from app.repositories.sql_payslip_repo import SQLPayslipRepo
from app.services.month_close_service import MonthCloseService

USER_ID = 1
YEAR = 2025
MONTH = 1


class _Repos:
    """Agrupa todos los repositorios sobre una misma sesión de prueba."""

    def __init__(self, session: AsyncSession) -> None:
        self.month_close: MonthCloseRepository = SQLMonthCloseRepo(session)
        self.income: IncomeRepository = SQLIncomeRepo(session)
        self.expense: ExpenseRepository = SQLExpenseRepo(session)
        self.debt: DebtRepository = SQLDebtRepo(session)
        self.investment: InvestmentRepository = SQLInvestmentRepo(session)
        self.bill: BillRepository = SQLBillRepo(session)
        self.payslip: PayslipRepository = SQLPayslipRepo(session)

    def service(self) -> MonthCloseService:
        return MonthCloseService(
            month_close_repo=self.month_close,
            income_repo=self.income,
            expense_repo=self.expense,
            debt_repo=self.debt,
            investment_repo=self.investment,
            bill_repo=self.bill,
            payslip_repo=self.payslip,
        )


async def _add_income(repos: _Repos, day: int = 15, amount: int = 5_000_000) -> None:
    await repos.income.add(
        user_id=USER_ID,
        category="Salario",
        amount=amount,
        description=f"Salario {YEAR}-{MONTH:02d}",
        date=date(YEAR, MONTH, day),
        source="Empresa ABC",
    )


async def _add_expense(repos: _Repos, day: int = 10, amount: int = 2_000_000) -> None:
    await repos.expense.add(
        user_id=USER_ID,
        category="Alimentación",
        amount=amount,
        description="Supermercado",
        date=date(YEAR, MONTH, day),
        merchant="Éxito",
    )


async def _add_debt(repos: _Repos, balance: int = 1_000_000) -> None:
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
    )


async def _add_investment(repos: _Repos, value: int = 10_000_000) -> None:
    await repos.investment.add(
        user_id=USER_ID,
        name="CDT Bancolombia",
        institution="Bancolombia",
        investment_type="cdt",
        invested_amount=value,
        current_value=value,
        start_date=date(YEAR, MONTH, 1),
    )


async def _add_payslip(repos: _Repos, verified: bool = True) -> None:
    await repos.payslip.add(
        user_id=USER_ID,
        period_start=date(YEAR, MONTH, 1),
        period_end=date(YEAR, MONTH, 31),
        payment_date=date(YEAR, MONTH, 25),
        employer_name="Empresa ABC",
        basic_salary=3_000_000,
        transport_allowance=162_000,
        total_earnings=3_162_000,
        health_contribution=120_000,
        pension_contribution=120_000,
        total_deductions=240_000,
        net_payment=2_922_000,
        smmlv_value=1_300_000,
        aux_transporte_value=162_000,
        uvt_value=47_065,
        days_worked=30,
        validation_status="verified" if verified else "pending",
    )


async def _add_bill(repos: _Repos, paid: bool = True) -> None:
    bill = await repos.bill.add(
        user_id=USER_ID,
        name="Internet Claro",
        provider="Claro",
        bill_type="internet",
        amount=120_000,
        billing_cycle_start=date(YEAR, MONTH, 1),
        billing_cycle_end=date(YEAR, MONTH, 31),
        due_date=date(YEAR, MONTH, 10),
        frequency="monthly",
    )
    if paid:
        await repos.bill.update(bill.id, is_paid=True)


@pytest.mark.asyncio
async def test_pre_close_checklist_incomplete_when_nothing_recorded(
    session: AsyncSession,
) -> None:
    """Antes de registrar anything → checklist incompleto."""
    repos = _Repos(session)
    service = repos.service()

    checklist = await service.pre_close_checklist(USER_ID, YEAR, MONTH)

    assert checklist["month"] == MONTH
    assert checklist["year"] == YEAR
    assert checklist["all_passed"] is False
    statuses = {item["item"] for item in checklist["items"]}
    assert {"payslip_verified", "bills_paid", "income_recorded", "expenses_recorded"} <= statuses
    assert any(
        item["item"] == "payslip_verified" and item["status"] == "fail"
        for item in checklist["items"]
    )
    assert any(
        item["item"] == "income_recorded" and item["status"] == "fail"
        for item in checklist["items"]
    )
    assert any(
        item["item"] == "expenses_recorded" and item["status"] == "fail"
        for item in checklist["items"]
    )


@pytest.mark.asyncio
async def test_pre_close_checklist_complete_when_all_recorded(
    session: AsyncSession,
) -> None:
    """Con nómina verificada, factura pagada, ingresos y gastos → completo."""
    repos = _Repos(session)
    service = repos.service()
    await _add_payslip(repos, verified=True)
    await _add_bill(repos, paid=True)
    await _add_income(repos)
    await _add_expense(repos)

    checklist = await service.pre_close_checklist(USER_ID, YEAR, MONTH)

    assert checklist["all_passed"] is True
    for item in checklist["items"]:
        assert item["status"] == "pass", item


@pytest.mark.asyncio
async def test_pre_close_checklist_fails_with_unpaid_bill(
    session: AsyncSession,
) -> None:
    """Una factura sin pagar deja el checklist incompleto."""
    repos = _Repos(session)
    service = repos.service()
    await _add_payslip(repos, verified=True)
    await _add_bill(repos, paid=False)
    await _add_income(repos)
    await _add_expense(repos)

    checklist = await service.pre_close_checklist(USER_ID, YEAR, MONTH)

    assert checklist["all_passed"] is False
    assert any(
        item["item"] == "bills_paid" and item["status"] == "fail" for item in checklist["items"]
    )


@pytest.mark.asyncio
async def test_month_close_perform_creates_record_with_correct_totals(
    session: AsyncSession,
) -> None:
    """Tras perform_close existe el registro con los totales calculados."""
    repos = _Repos(session)
    service = repos.service()
    await _add_income(repos, amount=5_000_000)
    await _add_expense(repos, amount=2_000_000)
    await _add_debt(repos, balance=1_000_000)
    await _add_investment(repos, value=10_000_000)

    close = await service.perform_close(USER_ID, YEAR, MONTH)

    assert close.total_income == 5_000_000
    assert close.total_expenses == 2_000_000
    assert close.net_savings == 3_000_000
    assert close.savings_rate == Decimal("60")
    assert close.total_debt_balance == 1_000_000
    assert close.total_investment_value == 10_000_000
    # patrimonio = inversión + ahorro - deuda
    assert close.net_worth == 12_000_000
    assert close.is_closed is True
    assert close.closed_at is not None
    assert close.period_start == date(YEAR, MONTH, 1)
    assert close.period_end == date(YEAR, MONTH, 31)


@pytest.mark.asyncio
async def test_get_close_returns_stored_record(session: AsyncSession) -> None:
    """Tras perform_close, get_close devuelve el registro guardado."""
    repos = _Repos(session)
    service = repos.service()
    await _add_income(repos)
    await _add_expense(repos)
    created = await service.perform_close(USER_ID, YEAR, MONTH)

    fetched = await service.get_close(USER_ID, YEAR, MONTH)

    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.total_income == created.total_income
    assert fetched.net_savings == created.net_savings


@pytest.mark.asyncio
async def test_get_close_returns_none_when_not_found(session: AsyncSession) -> None:
    """get_close de un mes sin cierre devuelve None."""
    repos = _Repos(session)
    service = repos.service()

    fetched = await service.get_close(USER_ID, 2025, 3)

    assert fetched is None


@pytest.mark.asyncio
async def test_list_closes_returns_all_closes(session: AsyncSession) -> None:
    """Tras varios cierres, list_closes devuelve todos."""
    repos = _Repos(session)
    service = repos.service()
    await _add_income(repos, amount=5_000_000)
    await _add_expense(repos, amount=2_000_000)
    await service.perform_close(USER_ID, 2025, 1)

    # Segundo mes: ajustar datos y cerrar febrero
    await repos.income.add(
        user_id=USER_ID,
        category="Salario",
        amount=6_000_000,
        description="Salario febrero",
        date=date(2025, 2, 15),
        source="Empresa ABC",
    )
    await repos.expense.add(
        user_id=USER_ID,
        category="Alimentación",
        amount=2_500_000,
        description="Supermercado",
        date=date(2025, 2, 10),
        merchant="Éxito",
    )
    await service.perform_close(USER_ID, 2025, 2)

    closes = await service.list_closes(USER_ID)

    assert len(closes) == 2
    months = {c.period_start.month for c in closes}
    assert months == {1, 2}
