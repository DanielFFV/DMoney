"""
SQL Implementation of MonthCloseRepository.

Uses SQLAlchemy 2.0 select() for queries.
Returns domain models, not ORM models.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.month_close import MonthClose as MonthCloseModel
from app.repositories.protocols import MonthCloseRepository, MonthClose


class SQLMonthCloseRepo(MonthCloseRepository):
    """SQLAlchemy implementation of MonthCloseRepository."""

    def __init__(self, session: AsyncSession):
        self.session = session

    def _to_domain(self, model: MonthCloseModel) -> MonthClose:
        """Convert ORM model to domain model."""
        return MonthClose(
            id=model.id,
            user_id=model.user_id,
            period_start=model.period_start,
            period_end=model.period_end,
            total_income=model.total_income,
            salary_income=model.salary_income,
            freelance_income=model.freelance_income,
            investment_income=model.investment_income,
            other_income=model.other_income,
            total_expenses=model.total_expenses,
            fixed_expenses=model.fixed_expenses,
            variable_expenses=model.variable_expenses,
            debt_payments=model.debt_payments,
            investment_contributions=model.investment_contributions,
            net_savings=model.net_savings,
            savings_rate=model.savings_rate,
            total_debt_balance=model.total_debt_balance,
            debt_paid_this_month=model.debt_paid_this_month,
            total_investment_value=model.total_investment_value,
            investment_returns=model.investment_returns,
            net_worth=model.net_worth,
            net_worth_change=model.net_worth_change,
            is_closed=model.is_closed,
            closed_at=model.closed_at,
            notes=model.notes,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    async def add(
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
        closed_at: Optional[datetime] = None,
        notes: Optional[str] = None,
    ) -> MonthClose:
        """Add a new month close record."""
        month_close = MonthCloseModel(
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

        self.session.add(month_close)
        await self.session.flush()
        await self.session.refresh(month_close)

        return self._to_domain(month_close)

    async def get_by_id(self, month_close_id: int) -> Optional[MonthClose]:
        """Get month close by ID."""
        stmt = select(MonthCloseModel).where(MonthCloseModel.id == month_close_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_domain(model)

    async def get_by_period(self, user_id: int, period_start: date) -> Optional[MonthClose]:
        """Get month close for a specific period."""
        stmt = select(MonthCloseModel).where(
            MonthCloseModel.user_id == user_id,
            MonthCloseModel.period_start == period_start,
        )

        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_domain(model)

    async def get_monthly(self, user_id: int, year: int, month: int) -> Optional[MonthClose]:
        """Get month close for a specific month."""
        start_date = date(year, month, 1)

        stmt = select(MonthCloseModel).where(
            MonthCloseModel.user_id == user_id,
            MonthCloseModel.period_start == start_date,
        )

        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_domain(model)

    async def get_recent(self, user_id: int, limit: int = 12) -> Sequence[MonthClose]:
        """Get recent month closes."""
        stmt = (
            select(MonthCloseModel)
            .where(MonthCloseModel.user_id == user_id)
            .order_by(MonthCloseModel.period_start.desc())
            .limit(limit)
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]

    async def update(
        self,
        month_close_id: int,
        **kwargs,
    ) -> Optional[MonthClose]:
        """Update a month close record."""
        stmt = select(MonthCloseModel).where(MonthCloseModel.id == month_close_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        allowed_fields = {
            "period_start",
            "period_end",
            "total_income",
            "salary_income",
            "freelance_income",
            "investment_income",
            "other_income",
            "total_expenses",
            "fixed_expenses",
            "variable_expenses",
            "debt_payments",
            "investment_contributions",
            "net_savings",
            "savings_rate",
            "total_debt_balance",
            "debt_paid_this_month",
            "total_investment_value",
            "investment_returns",
            "net_worth",
            "net_worth_change",
            "is_closed",
            "closed_at",
            "notes",
        }

        for key, value in kwargs.items():
            if key in allowed_fields and hasattr(model, key):
                setattr(model, key, value)

        await self.session.flush()
        await self.session.refresh(model)

        return self._to_domain(model)

    async def delete(self, month_close_id: int) -> bool:
        """Delete a month close record."""
        stmt = select(MonthCloseModel).where(MonthCloseModel.id == month_close_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return False

        await self.session.delete(model)
        await self.session.flush()

        return True

    async def get_net_worth_history(self, user_id: int, months: int = 12) -> Sequence[MonthClose]:
        """Get net worth history for specified months."""
        stmt = (
            select(MonthCloseModel)
            .where(
                MonthCloseModel.user_id == user_id,
                MonthCloseModel.is_closed == True,  # noqa: E712
            )
            .order_by(MonthCloseModel.period_start.desc())
            .limit(months)
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]
