"""
Cash flow service - thin over CashFlowRepository with business logic validation.

Includes :meth:`cash_flow_projection` (Task 5.3) which builds a day-by-day
projection for a given month using the income, expense, debt, bill and payslip
repositories.  Those repositories are optional so the service keeps working
with only the cash flow repository (backwards compatible with the API router).
"""

import calendar
from collections.abc import Sequence
from datetime import date, datetime
from typing import Any

from app.repositories.protocols import (
    BillRepository,
    CashFlow,
    CashFlowRepository,
    DebtRepository,
    ExpenseRepository,
    IncomeRepository,
    PayslipRepository,
)


def _period_bounds(year: int, month: int) -> tuple[date, date]:
    """Devuelve (primer día, último día) del mes/año dados."""
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


class CashFlowService:
    """Service for cash flow operations."""

    def __init__(
        self,
        repo: CashFlowRepository,
        income_repo: IncomeRepository | None = None,
        expense_repo: ExpenseRepository | None = None,
        debt_repo: DebtRepository | None = None,
        bill_repo: BillRepository | None = None,
        payslip_repo: PayslipRepository | None = None,
    ) -> None:
        self._repo = repo
        self._income_repo = income_repo
        self._expense_repo = expense_repo
        self._debt_repo = debt_repo
        self._bill_repo = bill_repo
        self._payslip_repo = payslip_repo

    async def add_cash_flow(
        self,
        user_id: int,
        projection_date: date,
        flow_type: str,
        category: str,
        description: str,
        amount: int,
        running_balance: int,
        is_projected: bool = True,
        is_confirmed: bool = False,
        confirmed_at: datetime | None = None,
        source_type: str | None = None,
        source_id: int | None = None,
        notes: str | None = None,
    ) -> CashFlow:
        """Add a new cash flow record with validation."""
        if not category or not category.strip():
            raise ValueError("category is required")
        if not description or not description.strip():
            raise ValueError("description is required")

        return await self._repo.add(
            user_id=user_id,
            projection_date=projection_date,
            flow_type=flow_type,
            category=category.strip(),
            description=description.strip(),
            amount=amount,
            running_balance=running_balance,
            is_projected=is_projected,
            is_confirmed=is_confirmed,
            confirmed_at=confirmed_at,
            source_type=source_type,
            source_id=source_id,
            notes=notes,
        )

    async def get_cash_flow(self, cash_flow_id: int) -> CashFlow | None:
        """Get cash flow by ID."""
        return await self._repo.get_by_id(cash_flow_id)

    async def get_monthly_cash_flows(
        self, user_id: int, year: int, month: int
    ) -> Sequence[CashFlow]:
        """Get all cash flows for a specific month."""
        return await self._repo.get_monthly(user_id, year, month)

    async def get_cash_flows_by_date_range(
        self, user_id: int, start_date: date, end_date: date
    ) -> Sequence[CashFlow]:
        """Get cash flows for a date range."""
        return await self._repo.get_by_date_range(user_id, start_date, end_date)

    async def get_cash_flows_by_source(
        self, source_type: str, source_id: int
    ) -> Sequence[CashFlow]:
        """Get cash flows by source entity."""
        return await self._repo.get_by_source(source_type, source_id)

    async def update_cash_flow(
        self, cash_flow_id: int, **kwargs: dict[str, Any]
    ) -> CashFlow | None:
        """Update a cash flow record."""
        return await self._repo.update(cash_flow_id, **kwargs)

    async def delete_cash_flow(self, cash_flow_id: int, **kwargs: dict[str, Any]) -> bool:
        """Delete a cash flow record."""
        return await self._repo.delete(cash_flow_id)

    async def get_latest_balance(self, user_id: int) -> int:
        """Get latest running balance for a user."""
        return await self._repo.get_latest_balance(user_id)

    # ── Task 5.3: cash flow projection ──────────────────────────────────

    async def cash_flow_projection(
        self,
        user_id: int,
        month: int,
        year: int,
        payday: int,
    ) -> dict[str, Any]:
        """Proyección día a día del flujo de caja para un mes.

        Recopila ingresos (nóminas y registros de ingreso), gastos, pagos de
        deuda y facturas pendientes del mes, y construye un flujo día a día con
        el balance acumulado.  ``payday`` es el día de pago del salario (se
        reporta en el resultado; los ingresos se colocan en su fecha real).

        Devuelve un diccionario con los totales del mes, el balance inicial y
        final, el ``free_cash``, y una lista ``flows`` con un entrada por día
        del mes que contenga movimiento.
        """
        start_date, end_date = _period_bounds(year, month)

        income_by_date, total_income = await self._income_by_date(user_id, year, month)
        expense_by_date, total_expenses = await self._expenses_by_date(user_id, year, month)
        debt_by_date, total_debt_payments = await self._debt_payments_by_date(user_id, year, month)
        bill_by_date, total_bills = await self._bills_by_date(user_id, year, month)

        starting_balance = await self._repo.get_latest_balance(user_id)

        flows, ending_balance = self._build_daily_flows(
            start_date,
            end_date,
            starting_balance,
            income_by_date,
            expense_by_date,
            debt_by_date,
            bill_by_date,
        )

        free_cash = (
            starting_balance + total_income - total_expenses - total_debt_payments - total_bills
        )

        return {
            "user_id": user_id,
            "year": year,
            "month": month,
            "payday": payday,
            "starting_balance": starting_balance,
            "total_income": total_income,
            "total_expenses": total_expenses,
            "total_debt_payments": total_debt_payments,
            "total_bills": total_bills,
            "ending_balance": ending_balance,
            "free_cash": free_cash,
            "flows": flows,
        }

    async def _income_by_date(
        self, user_id: int, year: int, month: int
    ) -> tuple[dict[date, int], int]:
        """Ingresos del mes agrupados por fecha y su total."""
        income_by_date: dict[date, int] = {}
        total_income = 0

        if self._payslip_repo is not None:
            payslips = await self._payslip_repo.get_monthly(user_id, year, month)
            for p in payslips:
                income_by_date[p.payment_date] = (
                    income_by_date.get(p.payment_date, 0) + p.net_payment
                )
                total_income += p.net_payment

        if self._income_repo is not None:
            incomes = await self._income_repo.get_monthly(user_id, year, month)
            for inc in incomes:
                income_by_date[inc.received_at.date()] = (
                    income_by_date.get(inc.received_at.date(), 0) + inc.amount
                )
                total_income += inc.amount

        return income_by_date, total_income

    async def _expenses_by_date(
        self, user_id: int, year: int, month: int
    ) -> tuple[dict[date, int], int]:
        """Gastos del mes agrupados por fecha y su total."""
        expense_by_date: dict[date, int] = {}
        total_expenses = 0

        if self._expense_repo is not None:
            expenses = await self._expense_repo.get_monthly(user_id, year, month)
            for exp in expenses:
                expense_by_date[exp.spent_at.date()] = (
                    expense_by_date.get(exp.spent_at.date(), 0) + exp.amount
                )
                total_expenses += exp.amount

        return expense_by_date, total_expenses

    async def _debt_payments_by_date(
        self, user_id: int, year: int, month: int
    ) -> tuple[dict[date, int], int]:
        """Cuotas de deuda activa agrupadas por fecha de pago y su total."""
        debt_by_date: dict[date, int] = {}
        total_debt_payments = 0

        if self._debt_repo is not None:
            debts = await self._debt_repo.get_active(user_id)
            for debt in debts:
                if debt.installment_amount and debt.installment_amount > 0:
                    pay_date = debt.next_payment_date
                    debt_by_date[pay_date] = debt_by_date.get(pay_date, 0) + debt.installment_amount
                    total_debt_payments += debt.installment_amount

        return debt_by_date, total_debt_payments

    async def _bills_by_date(
        self, user_id: int, year: int, month: int
    ) -> tuple[dict[date, int], int]:
        """Facturas pendientes del mes agrupadas por fecha de vencimiento y su total."""
        bill_by_date: dict[date, int] = {}
        total_bills = 0

        if self._bill_repo is not None:
            bills = await self._bill_repo.get_monthly(user_id, year, month)
            for bill in bills:
                if not bill.is_paid:
                    bill_by_date[bill.due_date] = bill_by_date.get(bill.due_date, 0) + bill.amount
                    total_bills += bill.amount

        return bill_by_date, total_bills

    def _build_daily_flows(
        self,
        start_date: date,
        end_date: date,
        starting_balance: int,
        income_by_date: dict[date, int],
        expense_by_date: dict[date, int],
        debt_by_date: dict[date, int],
        bill_by_date: dict[date, int],
    ) -> tuple[list[dict[str, Any]], int]:
        """Construye el flujo día a día con el balance acumulado."""
        flows: list[dict[str, Any]] = []
        running_balance = starting_balance
        current = start_date
        while current <= end_date:
            income = income_by_date.get(current, 0)
            expenses = expense_by_date.get(current, 0)
            debt_payment = debt_by_date.get(current, 0)
            bill = bill_by_date.get(current, 0)

            net_flow = income - expenses - debt_payment - bill
            running_balance += net_flow

            if income or expenses or debt_payment or bill:
                flows.append(
                    {
                        "date": current,
                        "day": current.day,
                        "income": income,
                        "expenses": expenses,
                        "debt_payments": debt_payment,
                        "bills": bill,
                        "net_flow": net_flow,
                        "running_balance": running_balance,
                    }
                )
            current = current.fromordinal(current.toordinal() + 1)

        return flows, running_balance
