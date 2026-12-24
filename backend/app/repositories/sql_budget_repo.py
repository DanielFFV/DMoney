"""
SQL Implementation of BudgetRepository.

Uses SQLAlchemy 2.0 select() for queries.
Returns domain models, not ORM models.
"""

from datetime import date
from typing import Optional, Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.budget import Budget as BudgetModel
from app.repositories.protocols import BudgetRepository, Budget


class SQLBudgetRepo(BudgetRepository):
    """SQLAlchemy implementation of BudgetRepository."""

    def __init__(self, session: AsyncSession):
        self.session = session

    def _to_domain(self, model: BudgetModel) -> Budget:
        """Convert ORM model to domain model."""
        return Budget(
            id=model.id,
            user_id=model.user_id,
            period_start=model.period_start,
            period_end=model.period_end,
            category=model.category,
            subcategory=model.subcategory,
            allocated_amount=model.allocated_amount,
            spent_amount=model.spent_amount,
            alert_threshold_pct=model.alert_threshold_pct,
            alert_triggered=model.alert_triggered,
            notes=model.notes,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    async def add(
        self,
        user_id: int,
        period_start: date,
        period_end: date,
        category: str,
        allocated_amount: int,
        subcategory: Optional[str] = None,
        alert_threshold_pct: int = 80,
        notes: Optional[str] = None,
    ) -> Budget:
        """Add a new budget record."""
        budget = BudgetModel(
            user_id=user_id,
            period_start=period_start,
            period_end=period_end,
            category=category,
            subcategory=subcategory,
            allocated_amount=allocated_amount,
            spent_amount=0,
            alert_threshold_pct=alert_threshold_pct,
            alert_triggered=False,
            notes=notes,
        )

        self.session.add(budget)
        await self.session.flush()
        await self.session.refresh(budget)

        return self._to_domain(budget)

    async def get_by_id(self, budget_id: int) -> Optional[Budget]:
        """Get budget by ID."""
        stmt = select(BudgetModel).where(BudgetModel.id == budget_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_domain(model)

    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Budget]:
        """Get all budgets for a specific month."""
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)

        stmt = (
            select(BudgetModel)
            .where(
                BudgetModel.user_id == user_id,
                BudgetModel.period_start >= start_date,
                BudgetModel.period_start < end_date,
            )
            .order_by(BudgetModel.period_start.asc(), BudgetModel.category.asc())
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]

    async def get_by_period_category(
        self,
        user_id: int,
        period_start: date,
        category: str,
        subcategory: Optional[str] = None,
    ) -> Optional[Budget]:
        """Get budget for a specific period and category."""
        stmt = select(BudgetModel).where(
            BudgetModel.user_id == user_id,
            BudgetModel.period_start == period_start,
            BudgetModel.category == category,
        )
        if subcategory is not None:
            stmt = stmt.where(BudgetModel.subcategory == subcategory)
        else:
            stmt = stmt.where(BudgetModel.subcategory.is_(None))

        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_domain(model)

    async def update(
        self,
        budget_id: int,
        **kwargs,
    ) -> Optional[Budget]:
        """Update a budget record."""
        stmt = select(BudgetModel).where(BudgetModel.id == budget_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        allowed_fields = {
            "period_start",
            "period_end",
            "category",
            "subcategory",
            "allocated_amount",
            "spent_amount",
            "alert_threshold_pct",
            "alert_triggered",
            "notes",
        }

        for key, value in kwargs.items():
            if key in allowed_fields and hasattr(model, key):
                setattr(model, key, value)

        await self.session.flush()
        await self.session.refresh(model)

        return self._to_domain(model)

    async def delete(self, budget_id: int) -> bool:
        """Delete a budget record."""
        stmt = select(BudgetModel).where(BudgetModel.id == budget_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return False

        await self.session.delete(model)
        await self.session.flush()

        return True

    async def get_total_allocated(
        self,
        user_id: int,
        period_start: date,
        period_end: date,
    ) -> int:
        """Get total allocated budget for a period."""
        stmt = select(func.coalesce(func.sum(BudgetModel.allocated_amount), 0)).where(
            BudgetModel.user_id == user_id,
            BudgetModel.period_start >= period_start,
            BudgetModel.period_end <= period_end,
        )

        result = await self.session.execute(stmt)
        return result.scalar() or 0
