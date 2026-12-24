"""
SQL Implementation of CashFlowRepository.

Uses SQLAlchemy 2.0 select() for queries.
Returns domain models, not ORM models.
"""

from datetime import date, datetime
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.cash_flow import CashFlow as CashFlowModel
from app.repositories.protocols import CashFlowRepository, CashFlow


class SQLCashFlowRepo(CashFlowRepository):
    """SQLAlchemy implementation of CashFlowRepository."""

    def __init__(self, session: AsyncSession):
        self.session = session

    def _to_domain(self, model: CashFlowModel) -> CashFlow:
        """Convert ORM model to domain model."""
        return CashFlow(
            id=model.id,
            user_id=model.user_id,
            projection_date=model.projection_date,
            flow_type=model.flow_type,
            category=model.category,
            description=model.description,
            amount=model.amount,
            running_balance=model.running_balance,
            is_projected=model.is_projected,
            is_confirmed=model.is_confirmed,
            confirmed_at=model.confirmed_at,
            source_type=model.source_type,
            source_id=model.source_id,
            notes=model.notes,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    async def add(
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
        confirmed_at: Optional[datetime] = None,
        source_type: Optional[str] = None,
        source_id: Optional[int] = None,
        notes: Optional[str] = None,
    ) -> CashFlow:
        """Add a new cash flow record."""
        cash_flow = CashFlowModel(
            user_id=user_id,
            projection_date=projection_date,
            flow_type=flow_type,
            category=category,
            description=description,
            amount=amount,
            running_balance=running_balance,
            is_projected=is_projected,
            is_confirmed=is_confirmed,
            confirmed_at=confirmed_at,
            source_type=source_type,
            source_id=source_id,
            notes=notes,
        )

        self.session.add(cash_flow)
        await self.session.flush()
        await self.session.refresh(cash_flow)

        return self._to_domain(cash_flow)

    async def get_by_id(self, cash_flow_id: int) -> Optional[CashFlow]:
        """Get cash flow by ID."""
        stmt = select(CashFlowModel).where(CashFlowModel.id == cash_flow_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_domain(model)

    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[CashFlow]:
        """Get all cash flows for a specific month."""
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)

        stmt = (
            select(CashFlowModel)
            .where(
                CashFlowModel.user_id == user_id,
                CashFlowModel.projection_date >= start_date,
                CashFlowModel.projection_date < end_date,
            )
            .order_by(CashFlowModel.projection_date.asc())
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]

    async def get_by_date_range(
        self,
        user_id: int,
        start_date: date,
        end_date: date,
    ) -> Sequence[CashFlow]:
        """Get cash flows for a date range."""
        stmt = (
            select(CashFlowModel)
            .where(
                CashFlowModel.user_id == user_id,
                CashFlowModel.projection_date >= start_date,
                CashFlowModel.projection_date <= end_date,
            )
            .order_by(CashFlowModel.projection_date.asc())
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]

    async def get_by_source(self, source_type: str, source_id: int) -> Sequence[CashFlow]:
        """Get cash flows by source entity."""
        stmt = (
            select(CashFlowModel)
            .where(
                CashFlowModel.source_type == source_type,
                CashFlowModel.source_id == source_id,
            )
            .order_by(CashFlowModel.projection_date.asc())
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]

    async def update(
        self,
        cash_flow_id: int,
        **kwargs,
    ) -> Optional[CashFlow]:
        """Update a cash flow record."""
        stmt = select(CashFlowModel).where(CashFlowModel.id == cash_flow_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        allowed_fields = {
            "projection_date",
            "flow_type",
            "category",
            "description",
            "amount",
            "running_balance",
            "is_projected",
            "is_confirmed",
            "confirmed_at",
            "source_type",
            "source_id",
            "notes",
        }

        for key, value in kwargs.items():
            if key in allowed_fields and hasattr(model, key):
                setattr(model, key, value)

        await self.session.flush()
        await self.session.refresh(model)

        return self._to_domain(model)

    async def delete(self, cash_flow_id: int) -> bool:
        """Delete a cash flow record."""
        stmt = select(CashFlowModel).where(CashFlowModel.id == cash_flow_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return False

        await self.session.delete(model)
        await self.session.flush()

        return True

    async def get_latest_balance(self, user_id: int) -> int:
        """Get latest running balance for a user."""
        stmt = (
            select(CashFlowModel.running_balance)
            .where(CashFlowModel.user_id == user_id)
            .order_by(CashFlowModel.projection_date.desc(), CashFlowModel.created_at.desc())
            .limit(1)
        )

        result = await self.session.execute(stmt)
        return result.scalar() or 0
