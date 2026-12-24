"""
Tests for Service layer.

Following TDD: First test fails, then implementation makes it pass.
"""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.protocols import (
    BillRepository,
    BudgetRepository,
    CashFlowRepository,
    Debt,
    DebtRepository,
    ExpenseRepository,
    IncomeRepository,
    InvestmentRepository,
    MonthCloseRepository,
    PayslipRepository,
)
from app.repositories.sql_bill_repo import SQLBillRepo
from app.repositories.sql_budget_repo import SQLBudgetRepo
from app.repositories.sql_cash_flow_repo import SQLCashFlowRepo
from app.repositories.sql_debt_repo import SQLDebtRepo
from app.repositories.sql_expense_repo import SQLExpenseRepo
from app.repositories.sql_income_repo import SQLIncomeRepo
from app.repositories.sql_investment_repo import SQLInvestmentRepo
from app.repositories.sql_month_close_repo import SQLMonthCloseRepo
from app.repositories.sql_payslip_repo import SQLPayslipRepo
from app.services.avalanche_service import AvalancheService
from app.services.bill_service import BillService
from app.services.budget_service import BudgetService
from app.services.cash_flow_service import CashFlowService
from app.services.debt_service import DebtService
from app.services.expense_service import ExpenseService
from app.services.income_service import IncomeService
from app.services.investment_service import InvestmentService
from app.services.month_close_service import MonthCloseService
from app.services.payslip_service import PayslipService


class TestIncomeService:
    """Tests for IncomeService."""

    @pytest.mark.asyncio
    async def test_add_income(self, session: AsyncSession):
        repo: IncomeRepository = SQLIncomeRepo(session)
        service = IncomeService(repo)
        income = await service.add_income(
            user_id=1,
            category="Salario",
            amount=5_000_000,
            description="Enero 2025",
            date=date(2025, 1, 15),
            source="Empresa ABC",
        )
        assert income.amount == 5_000_000
        assert income.category == "Salario"
        assert income.source == "Empresa ABC"
        assert income.received_at.date() == date(2025, 1, 15)

    @pytest.mark.asyncio
    async def test_add_income_negative_amount_raises(self, session: AsyncSession):
        repo: IncomeRepository = SQLIncomeRepo(session)
        service = IncomeService(repo)
        with pytest.raises(ValueError, match="amount must be positive"):
            await service.add_income(
                user_id=1,
                category="Salario",
                amount=-100,
                description="",
                date=date(2025, 1, 15),
                source="Empresa",
            )

    @pytest.mark.asyncio
    async def test_add_income_empty_category_raises(self, session: AsyncSession):
        repo: IncomeRepository = SQLIncomeRepo(session)
        service = IncomeService(repo)
        with pytest.raises(ValueError, match="category is required"):
            await service.add_income(
                user_id=1,
                category="",
                amount=5_000_000,
                description="",
                date=date(2025, 1, 15),
                source="Empresa",
            )

    @pytest.mark.asyncio
    async def test_add_income_empty_source_raises(self, session: AsyncSession):
        repo: IncomeRepository = SQLIncomeRepo(session)
        service = IncomeService(repo)
        with pytest.raises(ValueError, match="source is required"):
            await service.add_income(
                user_id=1,
                category="Salario",
                amount=5_000_000,
                description="",
                date=date(2025, 1, 15),
                source="",
            )

    @pytest.mark.asyncio
    async def test_get_income(self, session: AsyncSession):
        repo: IncomeRepository = SQLIncomeRepo(session)
        service = IncomeService(repo)
        income = await service.add_income(
            user_id=1,
            category="Salario",
            amount=5_000_000,
            description="",
            date=date(2025, 1, 15),
            source="Empresa",
        )
        fetched = await service.get_income(income.id, user_id=1)
        assert fetched is not None
        assert fetched.amount == 5_000_000

    @pytest.mark.asyncio
    async def test_get_income_not_found(self, session: AsyncSession):
        repo: IncomeRepository = SQLIncomeRepo(session)
        service = IncomeService(repo)
        fetched = await service.get_income(99999, user_id=1)
        assert fetched is None

    @pytest.mark.asyncio
    async def test_get_monthly_incomes(self, session: AsyncSession):
        repo: IncomeRepository = SQLIncomeRepo(session)
        service = IncomeService(repo)
        await service.add_income(
            user_id=1, category="Salario", amount=5_000_000, description="",
            date=date(2025, 1, 15), source="Empresa",
        )
        await service.add_income(
            user_id=1, category="Freelance", amount=1_000_000, description="",
            date=date(2025, 1, 20), source="Cliente",
        )
        await service.add_income(
            user_id=1, category="Salario", amount=5_000_000, description="",
            date=date(2025, 2, 15), source="Empresa",
        )
        jan = await service.get_monthly_incomes(1, 2025, 1)
        feb = await service.get_monthly_incomes(1, 2025, 2)
        assert len(jan) == 2
        assert len(feb) == 1
        assert sum(i.amount for i in jan) == 6_000_000

    @pytest.mark.asyncio
    async def test_update_income(self, session: AsyncSession):
        repo: IncomeRepository = SQLIncomeRepo(session)
        service = IncomeService(repo)
        income = await service.add_income(
            user_id=1, category="Salario", amount=5_000_000, description="",
            date=date(2025, 1, 15), source="Empresa",
        )
        updated = await service.update_income(
            income.id, user_id=1, amount=5_500_000, description="Aumento"
        )
        assert updated is not None
        assert updated.amount == 5_500_000
        assert updated.description == "Aumento"

    @pytest.mark.asyncio
    async def test_delete_income(self, session: AsyncSession):
        repo: IncomeRepository = SQLIncomeRepo(session)
        service = IncomeService(repo)
        income = await service.add_income(
            user_id=1, category="Salario", amount=5_000_000, description="",
            date=date(2025, 1, 15), source="Empresa",
        )
        result = await service.delete_income(income.id, user_id=1)
        assert result is True
        fetched = await service.get_income(income.id, user_id=1)
        assert fetched is None

    @pytest.mark.asyncio
    async def test_get_total_income(self, session: AsyncSession):
        repo: IncomeRepository = SQLIncomeRepo(session)
        service = IncomeService(repo)
        await service.add_income(
            user_id=1, category="Salario", amount=5_000_000, description="",
            date=date(2025, 1, 15), source="Empresa",
        )
        await service.add_income(
            user_id=1, category="Freelance", amount=1_000_000, description="",
            date=date(2025, 1, 20), source="Cliente",
        )
        total = await service.get_total_income(1, date(2025, 1, 1), date(2025, 1, 31))
        assert total == 6_000_000


class TestExpenseService:
    """Tests for ExpenseService."""

    @pytest.mark.asyncio
    async def test_add_expense(self, session: AsyncSession):
        repo: ExpenseRepository = SQLExpenseRepo(session)
        service = ExpenseService(repo)
        expense = await service.add_expense(
            user_id=1,
            category="Alimentación",
            amount=50_000,
            description="Supermercado",
            date=date(2025, 1, 15),
            merchant="Éxito",
        )
        assert expense.amount == 50_000
        assert expense.category == "Alimentación"
        assert expense.merchant == "Éxito"

    @pytest.mark.asyncio
    async def test_add_expense_negative_amount_raises(self, session: AsyncSession):
        repo: ExpenseRepository = SQLExpenseRepo(session)
        service = ExpenseService(repo)
        with pytest.raises(ValueError, match="amount must be positive"):
            await service.add_expense(
                user_id=1,
                category="Alimentación",
                amount=-500,
                description="",
                date=date(2025, 1, 15),
                merchant="Éxito",
            )

    @pytest.mark.asyncio
    async def test_add_expense_empty_category_raises(self, session: AsyncSession):
        repo: ExpenseRepository = SQLExpenseRepo(session)
        service = ExpenseService(repo)
        with pytest.raises(ValueError, match="category is required"):
            await service.add_expense(
                user_id=1,
                category="",
                amount=50_000,
                description="",
                date=date(2025, 1, 15),
                merchant="Éxito",
            )

    @pytest.mark.asyncio
    async def test_get_expense(self, session: AsyncSession):
        repo: ExpenseRepository = SQLExpenseRepo(session)
        service = ExpenseService(repo)
        expense = await service.add_expense(
            user_id=1, category="Alimentación", amount=50_000, description="",
            date=date(2025, 1, 15), merchant="Éxito",
        )
        fetched = await service.get_expense(expense.id, user_id=1)
        assert fetched is not None
        assert fetched.amount == 50_000

    @pytest.mark.asyncio
    async def test_get_monthly_expenses(self, session: AsyncSession):
        repo: ExpenseRepository = SQLExpenseRepo(session)
        service = ExpenseService(repo)
        await service.add_expense(
            user_id=1, category="Alimentación", amount=50_000, description="",
            date=date(2025, 1, 15), merchant="Éxito",
        )
        await service.add_expense(
            user_id=1, category="Transporte", amount=20_000, description="",
            date=date(2025, 1, 20), merchant="Metro",
        )
        jan = await service.get_monthly_expenses(1, 2025, 1)
        assert len(jan) == 2

    @pytest.mark.asyncio
    async def test_get_total_expense(self, session: AsyncSession):
        repo: ExpenseRepository = SQLExpenseRepo(session)
        service = ExpenseService(repo)
        await service.add_expense(
            user_id=1, category="Alimentación", amount=50_000, description="",
            date=date(2025, 1, 15), merchant="Éxito",
        )
        await service.add_expense(
            user_id=1, category="Transporte", amount=20_000, description="",
            date=date(2025, 1, 20), merchant="Metro",
        )
        total = await service.get_total_expense(1, date(2025, 1, 1), date(2025, 1, 31))
        assert total == 70_000


class TestDebtService:
    """Tests for DebtService."""

    @pytest.mark.asyncio
    async def test_add_debt(self, session: AsyncSession):
        repo: DebtRepository = SQLDebtRepo(session)
        service = DebtService(repo)
        debt = await service.add_debt(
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
        assert debt.name == "Tarjeta Davivienda"
        assert debt.current_balance == 1_500_000
        assert debt.ea_rate == Decimal("0.32")

    @pytest.mark.asyncio
    async def test_add_debt_negative_balance_raises(self, session: AsyncSession):
        repo: DebtRepository = SQLDebtRepo(session)
        service = DebtService(repo)
        with pytest.raises(ValueError, match="current_balance must be positive"):
            await service.add_debt(
                user_id=1,
                name="Tarjeta",
                institution="Banco",
                debt_type="credit_card",
                original_amount=2_000_000,
                current_balance=-100,
                ea_rate=Decimal("0.32"),
                mv_rate=Decimal("0.0235"),
                daily_rate=Decimal("0.00077"),
                start_date=date(2024, 1, 1),
                due_date=date(2025, 1, 15),
                next_payment_date=date(2025, 1, 15),
            )

    @pytest.mark.asyncio
    async def test_add_debt_invalid_ea_rate_raises(self, session: AsyncSession):
        repo: DebtRepository = SQLDebtRepo(session)
        service = DebtService(repo)
        with pytest.raises(ValueError, match="ea_rate must be between 0 and 1"):
            await service.add_debt(
                user_id=1,
                name="Tarjeta",
                institution="Banco",
                debt_type="credit_card",
                original_amount=2_000_000,
                current_balance=1_500_000,
                ea_rate=Decimal("1.5"),
                mv_rate=Decimal("0.0235"),
                daily_rate=Decimal("0.00077"),
                start_date=date(2024, 1, 1),
                due_date=date(2025, 1, 15),
                next_payment_date=date(2025, 1, 15),
            )

    @pytest.mark.asyncio
    async def test_get_active_debts(self, session: AsyncSession):
        repo: DebtRepository = SQLDebtRepo(session)
        service = DebtService(repo)
        await service.add_debt(
            user_id=1, name="Deuda A", institution="Banco", debt_type="credit_card",
            original_amount=1_000_000, current_balance=500_000,
            ea_rate=Decimal("0.30"), mv_rate=Decimal("0.02"), daily_rate=Decimal("0.0007"),
            start_date=date(2024, 1, 1), due_date=date(2025, 1, 15),
            next_payment_date=date(2025, 1, 15),
        )
        active = await service.get_active_debts(1)
        assert len(active) == 1

    @pytest.mark.asyncio
    async def test_get_total_debt(self, session: AsyncSession):
        repo: DebtRepository = SQLDebtRepo(session)
        service = DebtService(repo)
        await service.add_debt(
            user_id=1, name="Deuda A", institution="Banco", debt_type="credit_card",
            original_amount=1_000_000, current_balance=500_000,
            ea_rate=Decimal("0.30"), mv_rate=Decimal("0.02"), daily_rate=Decimal("0.0007"),
            start_date=date(2024, 1, 1), due_date=date(2025, 1, 15),
            next_payment_date=date(2025, 1, 15),
        )
        await service.add_debt(
            user_id=1, name="Deuda B", institution="Banco", debt_type="credit_card",
            original_amount=2_000_000, current_balance=1_500_000,
            ea_rate=Decimal("0.25"), mv_rate=Decimal("0.018"), daily_rate=Decimal("0.0006"),
            start_date=date(2024, 1, 1), due_date=date(2025, 2, 15),
            next_payment_date=date(2025, 2, 15),
        )
        total = await service.get_total_debt(1)
        assert total == 2_000_000


class TestInvestmentService:
    """Tests for InvestmentService."""

    @pytest.mark.asyncio
    async def test_add_investment(self, session: AsyncSession):
        repo: InvestmentRepository = SQLInvestmentRepo(session)
        service = InvestmentService(repo)
        investment = await service.add_investment(
            user_id=1,
            name="CDT Bancolombia",
            institution="Bancolombia",
            investment_type="cdt",
            invested_amount=10_000_000,
            current_value=10_500_000,
            start_date=date(2025, 1, 1),
        )
        assert investment.name == "CDT Bancolombia"
        assert investment.invested_amount == 10_000_000
        assert investment.current_value == 10_500_000

    @pytest.mark.asyncio
    async def test_add_investment_negative_invested_raises(self, session: AsyncSession):
        repo: InvestmentRepository = SQLInvestmentRepo(session)
        service = InvestmentService(repo)
        with pytest.raises(ValueError, match="invested_amount must be positive"):
            await service.add_investment(
                user_id=1,
                name="CDT",
                institution="Banco",
                investment_type="cdt",
                invested_amount=-100,
                current_value=0,
                start_date=date(2025, 1, 1),
            )

    @pytest.mark.asyncio
    async def test_get_active_investments(self, session: AsyncSession):
        repo: InvestmentRepository = SQLInvestmentRepo(session)
        service = InvestmentService(repo)
        await service.add_investment(
            user_id=1, name="CDT A", institution="Banco", investment_type="cdt",
            invested_amount=10_000_000, current_value=10_500_000, start_date=date(2025, 1, 1),
        )
        active = await service.get_active_investments(1)
        assert len(active) == 1

    @pytest.mark.asyncio
    async def test_get_total_investment_value(self, session: AsyncSession):
        repo: InvestmentRepository = SQLInvestmentRepo(session)
        service = InvestmentService(repo)
        await service.add_investment(
            user_id=1, name="CDT A", institution="Banco", investment_type="cdt",
            invested_amount=10_000_000, current_value=10_500_000, start_date=date(2025, 1, 1),
        )
        await service.add_investment(
            user_id=1, name="CDT B", institution="Banco", investment_type="cdt",
            invested_amount=20_000_000, current_value=21_000_000, start_date=date(2025, 2, 1),
        )
        total = await service.get_total_investment_value(1)
        assert total == 31_500_000


class TestBudgetService:
    """Tests for BudgetService."""

    @pytest.mark.asyncio
    async def test_add_budget(self, session: AsyncSession):
        repo: BudgetRepository = SQLBudgetRepo(session)
        service = BudgetService(repo)
        budget = await service.add_budget(
            user_id=1,
            period_start=date(2025, 1, 1),
            period_end=date(2025, 1, 31),
            category="Alimentación",
            allocated_amount=500_000,
        )
        assert budget.category == "Alimentación"
        assert budget.allocated_amount == 500_000

    @pytest.mark.asyncio
    async def test_add_budget_negative_allocated_raises(self, session: AsyncSession):
        repo: BudgetRepository = SQLBudgetRepo(session)
        service = BudgetService(repo)
        with pytest.raises(ValueError, match="allocated_amount must be positive"):
            await service.add_budget(
                user_id=1,
                period_start=date(2025, 1, 1),
                period_end=date(2025, 1, 31),
                category="Alimentación",
                allocated_amount=-100,
            )

    @pytest.mark.asyncio
    async def test_add_budget_invalid_period_raises(self, session: AsyncSession):
        repo: BudgetRepository = SQLBudgetRepo(session)
        service = BudgetService(repo)
        with pytest.raises(ValueError, match="period_end must be after period_start"):
            await service.add_budget(
                user_id=1,
                period_start=date(2025, 1, 31),
                period_end=date(2025, 1, 1),
                category="Alimentación",
                allocated_amount=500_000,
            )

    @pytest.mark.asyncio
    async def test_get_budget_by_period_category(self, session: AsyncSession):
        repo: BudgetRepository = SQLBudgetRepo(session)
        service = BudgetService(repo)
        await service.add_budget(
            user_id=1, period_start=date(2025, 1, 1), period_end=date(2025, 1, 31),
            category="Alimentación", allocated_amount=500_000,
        )
        found = await service.get_budget_by_period_category(
            1, date(2025, 1, 1), "Alimentación"
        )
        assert found is not None
        assert found.allocated_amount == 500_000

    @pytest.mark.asyncio
    async def test_get_total_allocated(self, session: AsyncSession):
        repo: BudgetRepository = SQLBudgetRepo(session)
        service = BudgetService(repo)
        await service.add_budget(
            user_id=1, period_start=date(2025, 1, 1), period_end=date(2025, 1, 31),
            category="Alimentación", allocated_amount=500_000,
        )
        await service.add_budget(
            user_id=1, period_start=date(2025, 1, 1), period_end=date(2025, 1, 31),
            category="Transporte", allocated_amount=200_000,
        )
        total = await service.get_total_allocated(1, date(2025, 1, 1), date(2025, 1, 31))
        assert total == 700_000


class TestPayslipService:
    """Tests for PayslipService."""

    @pytest.mark.asyncio
    async def test_add_payslip(self, session: AsyncSession):
        repo: PayslipRepository = SQLPayslipRepo(session)
        service = PayslipService(repo)
        payslip = await service.add_payslip(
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
        assert payslip.employer_name == "Empresa ABC"
        assert payslip.net_payment == 2_922_000

    @pytest.mark.asyncio
    async def test_add_payslip_negative_salary_raises(self, session: AsyncSession):
        repo: PayslipRepository = SQLPayslipRepo(session)
        service = PayslipService(repo)
        with pytest.raises(ValueError, match="basic_salary must be non-negative"):
            await service.add_payslip(
                user_id=1,
                period_start=date(2025, 1, 1),
                period_end=date(2025, 1, 31),
                payment_date=date(2025, 2, 5),
                employer_name="Empresa",
                basic_salary=-100,
                transport_allowance=0,
                total_earnings=0,
                health_contribution=0,
                pension_contribution=0,
                total_deductions=0,
                net_payment=0,
                smmlv_value=1_300_000,
                aux_transporte_value=0,
                uvt_value=0,
                days_worked=30,
            )

    @pytest.mark.asyncio
    async def test_add_payslip_invalid_period_raises(self, session: AsyncSession):
        repo: PayslipRepository = SQLPayslipRepo(session)
        service = PayslipService(repo)
        with pytest.raises(ValueError, match="period_end must be after period_start"):
            await service.add_payslip(
                user_id=1,
                period_start=date(2025, 1, 31),
                period_end=date(2025, 1, 1),
                payment_date=date(2025, 2, 5),
                employer_name="Empresa",
                basic_salary=3_000_000,
                transport_allowance=0,
                total_earnings=3_000_000,
                health_contribution=0,
                pension_contribution=0,
                total_deductions=0,
                net_payment=3_000_000,
                smmlv_value=1_300_000,
                aux_transporte_value=0,
                uvt_value=0,
                days_worked=30,
            )

    @pytest.mark.asyncio
    async def test_get_total_net(self, session: AsyncSession):
        repo: PayslipRepository = SQLPayslipRepo(session)
        service = PayslipService(repo)
        await service.add_payslip(
            user_id=1, period_start=date(2025, 1, 1), period_end=date(2025, 1, 31),
            payment_date=date(2025, 1, 31), employer_name="Empresa",
            basic_salary=3_000_000, transport_allowance=0, total_earnings=3_000_000,
            health_contribution=0, pension_contribution=0, total_deductions=0,
            net_payment=3_000_000, smmlv_value=1_300_000, aux_transporte_value=0,
            uvt_value=0, days_worked=30,
        )
        await service.add_payslip(
            user_id=1, period_start=date(2025, 2, 1), period_end=date(2025, 2, 28),
            payment_date=date(2025, 2, 28), employer_name="Empresa",
            basic_salary=3_000_000, transport_allowance=0, total_earnings=3_000_000,
            health_contribution=0, pension_contribution=0, total_deductions=0,
            net_payment=3_000_000, smmlv_value=1_300_000, aux_transporte_value=0,
            uvt_value=0, days_worked=28,
        )
        total = await service.get_total_net(1, date(2025, 1, 1), date(2025, 2, 28))
        assert total == 6_000_000


class TestBillService:
    """Tests for BillService."""

    @pytest.mark.asyncio
    async def test_add_bill(self, session: AsyncSession):
        repo: BillRepository = SQLBillRepo(session)
        service = BillService(repo)
        bill = await service.add_bill(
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
        assert bill.name == "Internet Claro"
        assert bill.amount == 120_000

    @pytest.mark.asyncio
    async def test_add_bill_negative_amount_raises(self, session: AsyncSession):
        repo: BillRepository = SQLBillRepo(session)
        service = BillService(repo)
        with pytest.raises(ValueError, match="amount must be positive"):
            await service.add_bill(
                user_id=1,
                name="Internet",
                provider="Claro",
                bill_type="internet",
                amount=-100,
                billing_cycle_start=date(2025, 1, 1),
                billing_cycle_end=date(2025, 1, 31),
                due_date=date(2025, 2, 10),
            )

    @pytest.mark.asyncio
    async def test_add_bill_empty_name_raises(self, session: AsyncSession):
        repo: BillRepository = SQLBillRepo(session)
        service = BillService(repo)
        with pytest.raises(ValueError, match="name is required"):
            await service.add_bill(
                user_id=1,
                name="",
                provider="Claro",
                bill_type="internet",
                amount=120_000,
                billing_cycle_start=date(2025, 1, 1),
                billing_cycle_end=date(2025, 1, 31),
                due_date=date(2025, 2, 10),
            )

    @pytest.mark.asyncio
    async def test_get_upcoming_bills(self, session: AsyncSession):
        repo: BillRepository = SQLBillRepo(session)
        service = BillService(repo)
        today = datetime.now(UTC).date()
        due = today + timedelta(days=5)
        await service.add_bill(
            user_id=1, name="Internet", provider="Claro", bill_type="internet",
            amount=120_000, billing_cycle_start=today,
            billing_cycle_end=today + timedelta(days=30),
            due_date=due,
        )
        upcoming = await service.get_upcoming_bills(1, days=30)
        assert len(upcoming) == 1
        assert upcoming[0].due_date == due

    @pytest.mark.asyncio
    async def test_get_total_due(self, session: AsyncSession):
        repo: BillRepository = SQLBillRepo(session)
        service = BillService(repo)
        await service.add_bill(
            user_id=1, name="Internet", provider="Claro", bill_type="internet",
            amount=120_000, billing_cycle_start=date(2025, 1, 1),
            billing_cycle_end=date(2025, 1, 31), due_date=date(2025, 2, 10),
        )
        await service.add_bill(
            user_id=1, name="Electricidad", provider="Enel", bill_type="electricidad",
            amount=80_000, billing_cycle_start=date(2025, 1, 1),
            billing_cycle_end=date(2025, 1, 31), due_date=date(2025, 2, 15),
        )
        total = await service.get_total_due(1, date(2025, 2, 1), date(2025, 2, 28))
        assert total == 200_000


class TestCashFlowService:
    """Tests for CashFlowService."""

    @pytest.mark.asyncio
    async def test_add_cash_flow(self, session: AsyncSession):
        repo: CashFlowRepository = SQLCashFlowRepo(session)
        service = CashFlowService(repo)
        cash_flow = await service.add_cash_flow(
            user_id=1,
            projection_date=date(2025, 1, 15),
            flow_type="income",
            category="Salario",
            description="Salario enero",
            amount=5_000_000,
            running_balance=5_000_000,
        )
        assert cash_flow.flow_type == "income"
        assert cash_flow.amount == 5_000_000
        assert cash_flow.running_balance == 5_000_000

    @pytest.mark.asyncio
    async def test_add_cash_flow_empty_category_raises(self, session: AsyncSession):
        repo: CashFlowRepository = SQLCashFlowRepo(session)
        service = CashFlowService(repo)
        with pytest.raises(ValueError, match="category is required"):
            await service.add_cash_flow(
                user_id=1,
                projection_date=date(2025, 1, 15),
                flow_type="income",
                category="",
                description="Salario",
                amount=5_000_000,
                running_balance=5_000_000,
            )

    @pytest.mark.asyncio
    async def test_get_latest_balance(self, session: AsyncSession):
        repo: CashFlowRepository = SQLCashFlowRepo(session)
        service = CashFlowService(repo)
        await service.add_cash_flow(
            user_id=1, projection_date=date(2025, 1, 15), flow_type="income",
            category="Salario", description="Enero", amount=5_000_000,
            running_balance=5_000_000,
        )
        await service.add_cash_flow(
            user_id=1, projection_date=date(2025, 2, 15), flow_type="income",
            category="Salario", description="Febrero", amount=5_000_000,
            running_balance=10_000_000,
        )
        latest = await service.get_latest_balance(1)
        assert latest == 10_000_000


class TestMonthCloseService:
    """Tests for MonthCloseService."""

    @pytest.mark.asyncio
    async def test_add_month_close(self, session: AsyncSession):
        repo: MonthCloseRepository = SQLMonthCloseRepo(session)
        service = MonthCloseService(repo)
        month_close = await service.add_month_close(
            user_id=1,
            period_start=date(2025, 1, 1),
            period_end=date(2025, 1, 31),
            total_income=5_000_000,
            total_expenses=2_000_000,
            net_savings=3_000_000,
            savings_rate=Decimal("60"),
            net_worth=50_000_000,
        )
        assert month_close.total_income == 5_000_000
        assert month_close.net_savings == 3_000_000

    @pytest.mark.asyncio
    async def test_add_month_close_invalid_period_raises(self, session: AsyncSession):
        repo: MonthCloseRepository = SQLMonthCloseRepo(session)
        service = MonthCloseService(repo)
        with pytest.raises(ValueError, match="period_end must be after period_start"):
            await service.add_month_close(
                user_id=1,
                period_start=date(2025, 1, 31),
                period_end=date(2025, 1, 1),
            )

    @pytest.mark.asyncio
    async def test_add_month_close_negative_income_raises(self, session: AsyncSession):
        repo: MonthCloseRepository = SQLMonthCloseRepo(session)
        service = MonthCloseService(repo)
        with pytest.raises(ValueError, match="total_income must be non-negative"):
            await service.add_month_close(
                user_id=1,
                period_start=date(2025, 1, 1),
                period_end=date(2025, 1, 31),
                total_income=-100,
            )

    @pytest.mark.asyncio
    async def test_get_month_close_by_period(self, session: AsyncSession):
        repo: MonthCloseRepository = SQLMonthCloseRepo(session)
        service = MonthCloseService(repo)
        await service.add_month_close(
            user_id=1, period_start=date(2025, 1, 1), period_end=date(2025, 1, 31),
            total_income=5_000_000, total_expenses=2_000_000,
        )
        found = await service.get_month_close_by_period(1, date(2025, 1, 1))
        assert found is not None
        assert found.total_income == 5_000_000

    @pytest.mark.asyncio
    async def test_get_recent_month_closes(self, session: AsyncSession):
        repo: MonthCloseRepository = SQLMonthCloseRepo(session)
        service = MonthCloseService(repo)
        await service.add_month_close(
            user_id=1, period_start=date(2025, 1, 1), period_end=date(2025, 1, 31),
            total_income=5_000_000, total_expenses=2_000_000,
        )
        recent = await service.get_recent_month_closes(1, limit=5)
        assert len(recent) == 1


class TestAvalancheService:
    """Tests for AvalancheService."""

    def _make_debt(
        self, name: str, balance: int, ea: float, monthly: int
    ) -> Debt:
        """Create a Debt domain model for testing."""
        return Debt(
            id=1,
            user_id=1,
            name=name,
            institution="Banco",
            debt_type="credit_card",
            original_amount=balance,
            current_balance=balance,
            ea_rate=Decimal(str(ea)),
            mv_rate=Decimal("0.02"),
            daily_rate=Decimal("0.0007"),
            monthly_fee=None,
            insurance_fee=None,
            start_date=datetime(2024, 1, 1, tzinfo=UTC),
            due_date=date(2025, 1, 15),
            next_payment_date=date(2025, 1, 15),
            end_date=None,
            total_installments=None,
            paid_installments=0,
            installment_amount=monthly,
            minimum_payment=None,
            minimum_payment_pct=None,
            is_active=True,
            is_closed=False,
            closed_at=None,
            avalanche_priority=0,
            notes=None,
            created_at=datetime(2024, 1, 1, tzinfo=UTC),
            updated_at=datetime(2024, 1, 1, tzinfo=UTC),
        )

    def test_analyze_avalanche(self):
        service = AvalancheService()
        debts = [
            self._make_debt("Tarjeta A", 1_000_000, 0.32, 50_000),
            self._make_debt("Tarjeta B", 500_000, 0.25, 30_000),
        ]
        result = service.analyze(debts, extra_monthly=200_000)
        assert "avalanche" in result
        assert "snowball" in result
        assert "minimums" in result
        assert result["avalanche"]["total_interest"] <= result["minimums"]["total_interest"]
        assert result["months_saved"] >= 0

    def test_analyze_empty_debts(self):
        service = AvalancheService()
        result = service.analyze([], extra_monthly=100_000)
        assert result == {}

    def test_next_action(self):
        service = AvalancheService()
        debts = [
            self._make_debt("Tarjeta A", 1_000_000, 0.32, 50_000),
        ]
        action = service.next_action(debts, extra_monthly=200_000)
        assert action["name"] == "Tarjeta A"
        assert action["extra_payment"] == 200_000

    def test_next_action_no_active_debts(self):
        service = AvalancheService()
        debts = [
            self._make_debt("Tarjeta A", 0, 0.32, 50_000),
        ]
        action = service.next_action(debts, extra_monthly=200_000)
        assert action == {}
