"""
Month close service - thin over MonthCloseRepository with business logic validation.
"""

from collections.abc import Sequence
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from app.repositories.protocols import MonthClose, MonthCloseRepository


class MonthCloseService:
    """Service for month close operations."""

    def __init__(self, repo: MonthCloseRepository) -> None:
        self._repo = repo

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
        if net_savings < 0:
            raise ValueError("net_savings must be non-negative")
        if net_worth < 0:
            raise ValueError("net_worth must be non-negative")

        return await self._repo.add(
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
        return await self._repo.get_by_id(month_close_id)

    async def get_month_close_by_period(
        self, user_id: int, period_start: date
    ) -> MonthClose | None:
        """Get month close for a specific period."""
        return await self._repo.get_by_period(user_id, period_start)

    async def get_monthly_month_close(
        self, user_id: int, year: int, month: int
    ) -> MonthClose | None:
        """Get month close for a specific month."""
        return await self._repo.get_monthly(user_id, year, month)

    async def get_recent_month_closes(
        self, user_id: int, limit: int = 12
    ) -> Sequence[MonthClose]:
        """Get recent month closes."""
        return await self._repo.get_recent(user_id, limit)

    async def update_month_close(
        self, month_close_id: int, **kwargs: dict[str, Any]
    ) -> MonthClose | None:
        """Update a month close record."""
        return await self._repo.update(month_close_id, **kwargs)

    async def delete_month_close(
        self, month_close_id: int, **kwargs: dict[str, Any]
    ) -> bool:
        """Delete a month close record."""
        return await self._repo.delete(month_close_id)

    async def get_net_worth_history(
        self, user_id: int, months: int = 12
    ) -> Sequence[MonthClose]:
        """Get net worth history for specified months."""
        return await self._repo.get_net_worth_history(user_id, months)
