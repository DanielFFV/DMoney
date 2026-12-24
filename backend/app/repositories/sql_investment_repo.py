"""
SQL Implementation of InvestmentRepository.

Uses SQLAlchemy 2.0 select() for queries.
Returns domain models, not ORM models.
"""

from datetime import date
from decimal import Decimal
from typing import Optional, Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.investment import Investment as InvestmentModel
from app.repositories.protocols import InvestmentRepository, Investment


class SQLInvestmentRepo(InvestmentRepository):
    """SQLAlchemy implementation of InvestmentRepository."""

    def __init__(self, session: AsyncSession):
        self.session = session

    def _to_domain(self, model: InvestmentModel) -> Investment:
        """Convert ORM model to domain model."""
        return Investment(
            id=model.id,
            user_id=model.user_id,
            name=model.name,
            institution=model.institution,
            investment_type=model.investment_type,
            invested_amount=model.invested_amount,
            current_value=model.current_value,
            ea_return=model.ea_return,
            mv_return=model.mv_return,
            start_date=model.start_date,
            maturity_date=model.maturity_date,
            last_valuation_date=model.last_valuation_date,
            is_active=model.is_active,
            is_liquid=model.is_liquid,
            total_returns=model.total_returns,
            notes=model.notes,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    async def add(
        self,
        user_id: int,
        name: str,
        institution: str,
        investment_type: str,
        invested_amount: int,
        current_value: int,
        start_date: date,
        ea_return: Optional[Decimal] = None,
        mv_return: Optional[Decimal] = None,
        maturity_date: Optional[date] = None,
        is_liquid: bool = True,
        notes: Optional[str] = None,
    ) -> Investment:
        """Add a new investment record."""
        investment = InvestmentModel(
            user_id=user_id,
            name=name,
            institution=institution,
            investment_type=investment_type,
            invested_amount=invested_amount,
            current_value=current_value,
            ea_return=ea_return,
            mv_return=mv_return,
            start_date=start_date,
            maturity_date=maturity_date,
            last_valuation_date=None,
            is_active=True,
            is_liquid=is_liquid,
            total_returns=0,
            notes=notes,
        )

        self.session.add(investment)
        await self.session.flush()
        await self.session.refresh(investment)

        return self._to_domain(investment)

    async def get_by_id(self, investment_id: int) -> Optional[Investment]:
        """Get investment by ID."""
        stmt = select(InvestmentModel).where(InvestmentModel.id == investment_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_domain(model)

    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Investment]:
        """Get all active investments for a specific month."""
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)

        stmt = (
            select(InvestmentModel)
            .where(
                InvestmentModel.user_id == user_id,
                InvestmentModel.is_active == True,  # noqa: E712
                InvestmentModel.start_date >= start_date,
                InvestmentModel.start_date < end_date,
            )
            .order_by(InvestmentModel.start_date.desc())
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]

    async def get_active(self, user_id: int) -> Sequence[Investment]:
        """Get all active investments for a user."""
        stmt = (
            select(InvestmentModel)
            .where(
                InvestmentModel.user_id == user_id,
                InvestmentModel.is_active == True,  # noqa: E712
            )
            .order_by(InvestmentModel.created_at.desc())
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]

    async def update(
        self,
        investment_id: int,
        **kwargs,
    ) -> Optional[Investment]:
        """Update an investment record."""
        stmt = select(InvestmentModel).where(InvestmentModel.id == investment_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        allowed_fields = {
            "name",
            "institution",
            "investment_type",
            "invested_amount",
            "current_value",
            "ea_return",
            "mv_return",
            "maturity_date",
            "last_valuation_date",
            "is_active",
            "is_liquid",
            "total_returns",
            "notes",
        }

        for key, value in kwargs.items():
            if key in allowed_fields and hasattr(model, key):
                setattr(model, key, value)

        await self.session.flush()
        await self.session.refresh(model)

        return self._to_domain(model)

    async def delete(self, investment_id: int) -> bool:
        """Delete an investment record."""
        stmt = select(InvestmentModel).where(InvestmentModel.id == investment_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return False

        await self.session.delete(model)
        await self.session.flush()

        return True

    async def get_total_value(self, user_id: int) -> int:
        """Get total investment value for a user."""
        stmt = select(func.coalesce(func.sum(InvestmentModel.current_value), 0)).where(
            InvestmentModel.user_id == user_id,
            InvestmentModel.is_active == True,  # noqa: E712
        )

        result = await self.session.execute(stmt)
        return result.scalar() or 0
