"""
Month close service - thin over MonthCloseRepository with business logic validation.

Computes the monthly close totals from the income, expense, debt and investment
repositories and persists a :class:`MonthClose` record.  The additional
repositories are optional so the service keeps working with only the month close
repository (backwards compatible); ``perform_close`` and ``pre_close_checklist``
need them to compute real totals.
"""

import calendar
from collections.abc import Sequence
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from app.repositories.protocols import (
    BillRepository,
    DebtRepository,
    ExpenseRepository,
    IncomeRepository,
    InvestmentRepository,
    MonthClose,
    MonthCloseRepository,
    PayslipRepository,
)


def _last_day_of_month(year: int, month: int) -> int:
    """Devuelve el número de días del mes dado."""
    return calendar.monthrange(year, month)[1]


def _period_bounds(year: int, month: int) -> tuple[date, date]:
    """Devuelve (primer día, último día) del mes/año dados."""
    return date(year, month, 1), date(year, month, _last_day_of_month(year, month))


def _format_cop(amount: int) -> str:
    """Formatea un monto en COP con separador de miles."""
    return f"{amount:,} COP".replace(",", ".")


class MonthCloseService:
    """Service for month close operations."""

    def __init__(
        self,
        month_close_repo: MonthCloseRepository,
        income_repo: IncomeRepository | None = None,
        expense_repo: ExpenseRepository | None = None,
        debt_repo: DebtRepository | None = None,
        investment_repo: InvestmentRepository | None = None,
        bill_repo: BillRepository | None = None,
        payslip_repo: PayslipRepository | None = None,
    ) -> None:
        self._month_close_repo = month_close_repo
        self._income_repo = income_repo
        self._expense_repo = expense_repo
        self._debt_repo = debt_repo
        self._investment_repo = investment_repo
        self._bill_repo = bill_repo
        self._payslip_repo = payslip_repo

    async def add_month_close(
        self,
        user_id: int,
        period_start: date,
        period_end: date,
        total_income: int = 0,
        salary_income: int = 0,
        freelance_income: int = 0,
        investment_income: int = 0,
        other_income: int = 0,
        total_expenses: int = 0,
        fixed_expenses: int = 0,
        variable_expenses: int = 0,
        debt_payments: int = 0,
        investment_contributions: int = 0,
        net_savings: int = 0,
        savings_rate: Decimal = Decimal("0"),
        total_debt_balance: int = 0,
        debt_paid_this_month: int = 0,
        total_investment_value: int = 0,
        investment_returns: int = 0,
        net_worth: int = 0,
        net_worth_change: int = 0,
        is_closed: bool = False,
        closed_at: datetime | None = None,
        notes: str | None = None,
    ) -> MonthClose:
        """Add a new month close record with validation."""
        if period_end < period_start:
            raise ValueError("period_end must be after period_start")
        if total_income < 0:
            raise ValueError("total_income must be non-negative")
        if total_expenses < 0:
            raise ValueError("total_expenses must be non-negative")
        if net_worth < 0:
            raise ValueError("net_worth must be non-negative")
        # net_savings may be negative (mes con pérdida). perform_close permite
        # cierres con saldo negativo para no bloquear operaciones legítimas.

        return await self._month_close_repo.add(
            user_id=user_id,
            period_start=period_start,
            period_end=period_end,
            total_income=total_income,
            salary_income=salary_income,
            freelance_income=freelance_income,
            investment_income=investment_income,
            other_income=other_income,
            total_expenses=total_expenses,
            fixed_expenses=fixed_expenses,
            variable_expenses=variable_expenses,
            debt_payments=debt_payments,
            investment_contributions=investment_contributions,
            net_savings=net_savings,
            savings_rate=savings_rate,
            total_debt_balance=total_debt_balance,
            debt_paid_this_month=debt_paid_this_month,
            total_investment_value=total_investment_value,
            investment_returns=investment_returns,
            net_worth=net_worth,
            net_worth_change=net_worth_change,
            is_closed=is_closed,
            closed_at=closed_at,
            notes=notes,
        )

    async def get_month_close(self, month_close_id: int) -> MonthClose | None:
        """Get month close by ID."""
        return await self._month_close_repo.get_by_id(month_close_id)

    async def get_month_close_by_period(
        self, user_id: int, period_start: date
    ) -> MonthClose | None:
        """Get month close for a specific period."""
        return await self._month_close_repo.get_by_period(user_id, period_start)

    async def get_monthly_month_close(
        self, user_id: int, year: int, month: int
    ) -> MonthClose | None:
        """Get month close for a specific month."""
        return await self._month_close_repo.get_monthly(user_id, year, month)

    async def get_recent_month_closes(self, user_id: int, limit: int = 12) -> Sequence[MonthClose]:
        """Get recent month closes."""
        return await self._month_close_repo.get_recent(user_id, limit)

    async def update_month_close(
        self, month_close_id: int, **kwargs: dict[str, Any]
    ) -> MonthClose | None:
        """Update a month close record."""
        return await self._month_close_repo.update(month_close_id, **kwargs)

    async def delete_month_close(self, month_close_id: int, **kwargs: dict[str, Any]) -> bool:
        """Delete a month close record."""
        return await self._month_close_repo.delete(month_close_id)

    async def get_net_worth_history(self, user_id: int, months: int = 12) -> Sequence[MonthClose]:
        """Get net worth history for specified months."""
        return await self._month_close_repo.get_net_worth_history(user_id, months)

    # ── Task 5.2: monthly close checklist + perform close ──────────────────

    async def pre_close_checklist(self, user_id: int, year: int, month: int) -> dict[str, Any]:
        """Checklist de ítems a verificar antes de cerrar el mes.

        Devuelve un diccionario con ``month``, ``year``, ``all_passed`` y una
        lista de ``items``, cada uno con ``item``, ``label``, ``status``
        ("pass"/"fail") y ``detail``.
        """
        start_date, end_date = _period_bounds(year, month)

        items: list[dict[str, Any]] = [
            await self._checklist_payslip(user_id, year, month),
            await self._checklist_bills(user_id, year, month),
            await self._checklist_income(user_id, start_date, end_date),
            await self._checklist_expenses(user_id, start_date, end_date),
            await self._checklist_debts(user_id),
        ]

        all_passed = all(item["status"] == "pass" for item in items)

        return {
            "month": month,
            "year": year,
            "all_passed": all_passed,
            "items": items,
        }

    async def _checklist_payslip(self, user_id: int, year: int, month: int) -> dict[str, Any]:
        detail = "No hay nóminas registradas para el mes"
        verified = False
        if self._payslip_repo is not None:
            payslips = await self._payslip_repo.get_monthly(user_id, year, month)
            verified_list = [p for p in payslips if p.validation_status == "verified"]
            if verified_list:
                verified = True
                detail = f"{len(verified_list)} nómina(s) verificada(s)"
            elif payslips:
                detail = "Hay nóminas pero ninguna verificada"
        return {
            "item": "payslip_verified",
            "label": "Nómina verificada",
            "status": "pass" if verified else "fail",
            "detail": detail,
        }

    async def _checklist_bills(self, user_id: int, year: int, month: int) -> dict[str, Any]:
        detail = "No hay facturas programadas para el mes"
        bills_paid = True
        if self._bill_repo is not None:
            bills = await self._bill_repo.get_monthly(user_id, year, month)
            if not bills:
                detail = "No hay facturas programadas para el mes"
            else:
                unpaid = [b for b in bills if not b.is_paid]
                if unpaid:
                    bills_paid = False
                    detail = f"{len(unpaid)} factura(s) sin pagar"
                else:
                    detail = f"{len(bills)} factura(s) pagada(s)"
        return {
            "item": "bills_paid",
            "label": "Facturas pagadas",
            "status": "pass" if bills_paid else "fail",
            "detail": detail,
        }

    async def _checklist_income(
        self, user_id: int, start_date: date, end_date: date
    ) -> dict[str, Any]:
        detail = "Sin ingresos registrados"
        income_recorded = False
        if self._income_repo is not None:
            total_income = await self._income_repo.get_total(user_id, start_date, end_date)
            if total_income > 0:
                income_recorded = True
                detail = _format_cop(total_income)
        return {
            "item": "income_recorded",
            "label": "Ingresos registrados",
            "status": "pass" if income_recorded else "fail",
            "detail": detail,
        }

    async def _checklist_expenses(
        self, user_id: int, start_date: date, end_date: date
    ) -> dict[str, Any]:
        detail = "Sin gastos registrados"
        expenses_recorded = False
        if self._expense_repo is not None:
            total_expenses = await self._expense_repo.get_total(user_id, start_date, end_date)
            if total_expenses > 0:
                expenses_recorded = True
                detail = _format_cop(total_expenses)
        return {
            "item": "expenses_recorded",
            "label": "Gastos registrados",
            "status": "pass" if expenses_recorded else "fail",
            "detail": detail,
        }

    async def _checklist_debts(self, user_id: int) -> dict[str, Any]:
        """Estado de deudas para el checklist.

        Las deudas existentes no son un bloqueo para cerrar el mes: un usuario
        puede tener saldo de deuda y cerrar igual. Por este ítem siempre se
        devuelve ``"pass"``; el saldo de deuda solo se informa en ``detail``.
        """
        detail = "Sin deudas activas"
        if self._debt_repo is not None:
            total_debt = await self._debt_repo.get_total(user_id)
            if total_debt > 0:
                detail = _format_cop(total_debt) + " en saldo de deuda"
        return {
            "item": "debts_recorded",
            "label": "Deudas registradas",
            "status": "pass",
            "detail": detail,
        }

    async def perform_close(self, user_id: int, year: int, month: int) -> MonthClose:
        """Calcula los totales del mes y guarda el cierre mensual en BD.

        Nota: un mes con saldo negativo (pérdida) sí puede cerrarse. Esta ruta
        persiste a través del repositorio directamente, por lo que no aplica la
        validación ``net_savings >= 0`` de ``add_month_close`` (esa validación
        solo rige el uso directo de ese método). Se permite cierre con pérdida
        para no bloquear operaciones legítimas de cierre mensual.
        """
        start_date, end_date = _period_bounds(year, month)
        now = datetime.now(UTC)

        total_income = 0
        total_expenses = 0
        if self._income_repo is not None:
            total_income = await self._income_repo.get_total(user_id, start_date, end_date)
        if self._expense_repo is not None:
            total_expenses = await self._expense_repo.get_total(user_id, start_date, end_date)

        net_savings = total_income - total_expenses
        savings_rate = (
            Decimal(net_savings) / Decimal(total_income) * Decimal(100)
            if total_income > 0
            else Decimal("0")
        )

        total_debt_balance = 0
        if self._debt_repo is not None:
            total_debt_balance = await self._debt_repo.get_total(user_id)

        total_investment_value = 0
        if self._investment_repo is not None:
            total_investment_value = await self._investment_repo.get_total_value(user_id)

        net_worth = total_investment_value + net_savings - total_debt_balance

        existing = await self._month_close_repo.get_monthly(user_id, year, month)
        if existing is not None:
            updated = await self._month_close_repo.update(
                existing.id,
                total_income=total_income,
                total_expenses=total_expenses,
                net_savings=net_savings,
                savings_rate=savings_rate,
                total_debt_balance=total_debt_balance,
                total_investment_value=total_investment_value,
                net_worth=net_worth,
                is_closed=True,
                closed_at=now,
            )
            if updated is None:
                raise RuntimeError("month close update returned None")
            return updated

        return await self._month_close_repo.add(
            user_id=user_id,
            period_start=start_date,
            period_end=end_date,
            total_income=total_income,
            total_expenses=total_expenses,
            net_savings=net_savings,
            savings_rate=savings_rate,
            total_debt_balance=total_debt_balance,
            total_investment_value=total_investment_value,
            net_worth=net_worth,
            is_closed=True,
            closed_at=now,
        )

    async def get_close(self, user_id: int, year: int, month: int) -> MonthClose | None:
        """Obtiene el cierre mensual de un año/mes."""
        return await self._month_close_repo.get_monthly(user_id, year, month)

    async def list_closes(self, user_id: int) -> list[MonthClose]:
        """Lista todos los cierres realizados.

        Devuelve hasta los primeros 1000 cierres (límite de paginación por
        seguridad); para conjuntos mayores de 1000 registros se paginará
        externamente.
        """
        return list(await self._month_close_repo.get_recent(user_id, limit=1000))
