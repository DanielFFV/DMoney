"""
Tests for Repository Protocols and SQL Implementations.

Following TDD: First test fails, then implementation makes it pass.
"""

import pytest
from datetime import date
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.protocols import IncomeRepository
from app.repositories.sql_income_repo import SQLIncomeRepo


class TestIncomeRepository:
    """Tests for IncomeRepository protocol and SQL implementation."""

    @pytest.mark.asyncio
    async def test_income_repo_add_and_get(self, session: AsyncSession):
        """Test adding and retrieving an income record."""
        repo: IncomeRepository = SQLIncomeRepo(session)
        
        income = await repo.add(
            user_id=1,
            category="Salario",
            amount=5_000_000,
            description="Enero 2025",
            date=date(2025, 1, 15),
            source="Empresa ABC",
        )
        
        fetched = await repo.get_by_id(income.id)
        
        assert fetched is not None
        assert fetched.amount == 5_000_000
        assert fetched.category == "Salario"
        assert fetched.description == "Enero 2025"
        assert fetched.source == "Empresa ABC"
        assert fetched.received_at.date() == date(2025, 1, 15)

    @pytest.mark.asyncio
    async def test_income_repo_get_monthly(self, session: AsyncSession):
        """Test getting monthly income records."""
        repo: IncomeRepository = SQLIncomeRepo(session)
        
        await repo.add(user_id=1, category="Salario", amount=5_000_000, description="", date=date(2025, 1, 15), source="Empresa")
        await repo.add(user_id=1, category="Freelance", amount=1_000_000, description="", date=date(2025, 1, 20), source="Cliente")
        await repo.add(user_id=1, category="Salario", amount=5_000_000, description="", date=date(2025, 2, 15), source="Empresa")
        
        january_incomes = await repo.get_monthly(1, 2025, 1)
        february_incomes = await repo.get_monthly(1, 2025, 2)
        
        assert len(january_incomes) == 2
        assert len(february_incomes) == 1
        assert sum(i.amount for i in january_incomes) == 6_000_000
        assert february_incomes[0].amount == 5_000_000

    @pytest.mark.asyncio
    async def test_income_repo_update(self, session: AsyncSession):
        """Test updating an income record."""
        repo: IncomeRepository = SQLIncomeRepo(session)
        
        income = await repo.add(user_id=1, category="Salario", amount=5_000_000, description="", date=date(2025, 1, 15), source="Empresa")
        
        updated = await repo.update(income.id, amount=5_500_000, description="Aumento")
        
        assert updated.amount == 5_500_000
        assert updated.description == "Aumento"
        assert updated.category == "Salario"  # unchanged

    @pytest.mark.asyncio
    async def test_income_repo_delete(self, session: AsyncSession):
        """Test deleting an income record."""
        repo: IncomeRepository = SQLIncomeRepo(session)
        
        income = await repo.add(user_id=1, category="Salario", amount=5_000_000, description="", date=date(2025, 1, 15), source="Empresa")
        
        await repo.delete(income.id)
        
        fetched = await repo.get_by_id(income.id)
        assert fetched is None

    @pytest.mark.asyncio
    async def test_income_repo_get_total(self, session: AsyncSession):
        """Test getting total income for a period."""
        repo: IncomeRepository = SQLIncomeRepo(session)
        
        await repo.add(user_id=1, category="Salario", amount=5_000_000, description="", date=date(2025, 1, 15), source="Empresa")
        await repo.add(user_id=1, category="Freelance", amount=1_000_000, description="", date=date(2025, 1, 20), source="Cliente")
        await repo.add(user_id=1, category="Salario", amount=5_000_000, description="", date=date(2025, 2, 15), source="Empresa")
        
        jan_total = await repo.get_total(1, date(2025, 1, 1), date(2025, 1, 31))
        feb_total = await repo.get_total(1, date(2025, 2, 1), date(2025, 2, 28))
        
        assert jan_total == 6_000_000
        assert feb_total == 5_000_000


class TestExpenseRepository:
    """Tests for ExpenseRepository protocol and SQL implementation."""

    @pytest.mark.asyncio
    async def test_expense_repo_add_and_get(self, session: AsyncSession):
        """Test adding and retrieving an expense record."""
        from app.repositories.protocols import ExpenseRepository
        from app.repositories.sql_expense_repo import SQLExpenseRepo
        
        repo: ExpenseRepository = SQLExpenseRepo(session)
        
        expense = await repo.add(
            user_id=1,
            category="Alimentación",
            amount=50_000,
            description="Supermercado",
            date=date(2025, 1, 15),
            merchant="Éxito",
        )
        
        fetched = await repo.get_by_id(expense.id)
        
        assert fetched is not None
        assert fetched.amount == 50_000
        assert fetched.category == "Alimentación"
        assert fetched.merchant == "Éxito"

    @pytest.mark.asyncio
    async def test_expense_repo_get_monthly(self, session: AsyncSession):
        """Test getting monthly expense records."""
        from app.repositories.protocols import ExpenseRepository
        from app.repositories.sql_expense_repo import SQLExpenseRepo
        
        repo: ExpenseRepository = SQLExpenseRepo(session)
        
        await repo.add(user_id=1, category="Alimentación", amount=50_000, description="", date=date(2025, 1, 15), merchant="Éxito")
        await repo.add(user_id=1, category="Transporte", amount=20_000, description="", date=date(2025, 1, 20), merchant="Metro")
        await repo.add(user_id=1, category="Alimentación", amount=30_000, description="", date=date(2025, 2, 15), merchant="Carulla")
        
        january_expenses = await repo.get_monthly(1, 2025, 1)
        february_expenses = await repo.get_monthly(1, 2025, 2)
        
        assert len(january_expenses) == 2
        assert len(february_expenses) == 1


class TestDebtRepository:
    """Tests for DebtRepository protocol and SQL implementation."""

    @pytest.mark.asyncio
    async def test_debt_repo_add_and_get(self, session: AsyncSession):
        """Test adding and retrieving a debt record."""
        from app.repositories.protocols import DebtRepository
        from app.repositories.sql_debt_repo import SQLDebtRepo
        from decimal import Decimal
        
        repo: DebtRepository = SQLDebtRepo(session)
        
        debt = await repo.add(
            user_id=1,
            name="Tarjeta Davivienda",
            institution="Davivienda",
            debt_type="credit_card",
            original_amount=2_000_000,
            current_balance=1_500_000,
            ea_rate=Decimal("0.32"),
            mv_rate=Decimal("0.0235"),
            daily_rate=Decimal("0.00077"),
            start_date=date(2024, 1, 1),
            due_date=date(2025, 1, 15),
            next_payment_date=date(2025, 1, 15),
        )
        
        fetched = await repo.get_by_id(debt.id)
        
        assert fetched is not None
        assert fetched.name == "Tarjeta Davivienda"
        assert fetched.current_balance == 1_500_000
        assert fetched.ea_rate == Decimal("0.32")


class TestInvestmentRepository:
    """Tests for InvestmentRepository protocol and SQL implementation."""

    @pytest.mark.asyncio
    async def test_investment_repo_add_and_get(self, session: AsyncSession):
        """Test adding and retrieving an investment record."""
        from app.repositories.protocols import InvestmentRepository
        from app.repositories.sql_investment_repo import SQLInvestmentRepo
        
        repo: InvestmentRepository = SQLInvestmentRepo(session)
        
        investment = await repo.add(
            user_id=1,
            name="CDT Bancolombia",
            institution="Bancolombia",
            investment_type="cdt",
            invested_amount=10_000_000,
            current_value=10_500_000,
            start_date=date(2025, 1, 1),
        )
        
        fetched = await repo.get_by_id(investment.id)
        
        assert fetched is not None
        assert fetched.name == "CDT Bancolombia"
        assert fetched.invested_amount == 10_000_000
        assert fetched.current_value == 10_500_000


class TestBudgetRepository:
    """Tests for BudgetRepository protocol and SQL implementation."""

    @pytest.mark.asyncio
    async def test_budget_repo_add_and_get(self, session: AsyncSession):
        """Test adding and retrieving a budget record."""
        from app.repositories.protocols import BudgetRepository
        from app.repositories.sql_budget_repo import SQLBudgetRepo
        
        repo: BudgetRepository = SQLBudgetRepo(session)
        
        budget = await repo.add(
            user_id=1,
            period_start=date(2025, 1, 1),
            period_end=date(2025, 1, 31),
            category="Alimentación",
            allocated_amount=500_000,
        )
        
        fetched = await repo.get_by_id(budget.id)
        
        assert fetched is not None
        assert fetched.category == "Alimentación"
        assert fetched.allocated_amount == 500_000


class TestPayslipRepository:
    """Tests for PayslipRepository protocol and SQL implementation."""

    @pytest.mark.asyncio
    async def test_payslip_repo_add_and_get(self, session: AsyncSession):
        """Test adding and retrieving a payslip record."""
        from app.repositories.protocols import PayslipRepository
        from app.repositories.sql_payslip_repo import SQLPayslipRepo
        
        repo: PayslipRepository = SQLPayslipRepo(session)
        
        payslip = await repo.add(
            user_id=1,
            period_start=date(2025, 1, 1),
            period_end=date(2025, 1, 31),
            payment_date=date(2025, 2, 5),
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
        )
        
        fetched = await repo.get_by_id(payslip.id)
        
        assert fetched is not None
        assert fetched.employer_name == "Empresa ABC"
        assert fetched.net_payment == 2_922_000


class TestBillRepository:
    """Tests for BillRepository protocol and SQL implementation."""

    @pytest.mark.asyncio
    async def test_bill_repo_add_and_get(self, session: AsyncSession):
        """Test adding and retrieving a bill record."""
        from app.repositories.protocols import BillRepository
        from app.repositories.sql_bill_repo import SQLBillRepo
        
        repo: BillRepository = SQLBillRepo(session)
        
        bill = await repo.add(
            user_id=1,
            name="Internet Claro",
            provider="Claro",
            bill_type="internet",
            amount=120_000,
            billing_cycle_start=date(2025, 1, 1),
            billing_cycle_end=date(2025, 1, 31),
            due_date=date(2025, 2, 10),
            frequency="monthly",
        )
        
        fetched = await repo.get_by_id(bill.id)
        
        assert fetched is not None
        assert fetched.name == "Internet Claro"
        assert fetched.amount == 120_000


class TestCashFlowRepository:
    """Tests for CashFlowRepository protocol and SQL implementation."""

    @pytest.mark.asyncio
    async def test_cash_flow_repo_add_and_get(self, session: AsyncSession):
        """Test adding and retrieving a cash flow record."""
        from app.repositories.protocols import CashFlowRepository
        from app.repositories.sql_cash_flow_repo import SQLCashFlowRepo
        
        repo: CashFlowRepository = SQLCashFlowRepo(session)
        
        cash_flow = await repo.add(
            user_id=1,
            projection_date=date(2025, 1, 15),
            flow_type="income",
            category="Salario",
            description="Salario enero",
            amount=5_000_000,
            running_balance=5_000_000,
            is_projected=True,
        )
        
        fetched = await repo.get_by_id(cash_flow.id)
        
        assert fetched is not None
        assert fetched.flow_type == "income"
        assert fetched.amount == 5_000_000
        assert fetched.running_balance == 5_000_000


class TestMonthCloseRepository:
    """Tests for MonthCloseRepository protocol and SQL implementation."""

    @pytest.mark.asyncio
    async def test_month_close_repo_add_and_get(self, session: AsyncSession):
        """Test adding and retrieving a month close record."""
        from app.repositories.protocols import MonthCloseRepository
        from app.repositories.sql_month_close_repo import SQLMonthCloseRepo
        
        repo: MonthCloseRepository = SQLMonthCloseRepo(session)
        
        month_close = await repo.add(
            user_id=1,
            period_start=date(2025, 1, 1),
            period_end=date(2025, 1, 31),
            total_income=5_000_000,
            total_expenses=2_000_000,
            net_savings=3_000_000,
            savings_rate=Decimal("60"),
            net_worth=50_000_000,
        )
        
        fetched = await repo.get_by_id(month_close.id)
        
        assert fetched is not None
        assert fetched.total_income == 5_000_000
        assert fetched.net_savings == 3_000_000