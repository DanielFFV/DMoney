"""
SQL Implementation of DebtRepository.

Uses SQLAlchemy 2.0 select() for queries.
Returns domain models, not ORM models.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional, Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.debt import Debt as DebtModel
from app.repositories.protocols import DebtRepository, Debt


class SQLDebtRepo(DebtRepository):
    """SQLAlchemy implementation of DebtRepository."""

    def __init__(self, session: AsyncSession):
        self.session = session

    def _to_domain(self, model: DebtModel) -> Debt:
        """Convert ORM model to domain model."""
        return Debt(
            id=model.id,
            user_id=model.user_id,
            name=model.name,
            institution=model.institution,
            debt_type=model.debt_type,
            original_amount=model.original_amount,
            current_balance=model.current_balance,
            ea_rate=model.ea_rate,
            mv_rate=model.mv_rate,
            daily_rate=model.daily_rate,
            monthly_fee=model.monthly_fee,
            insurance_fee=model.insurance_fee,
            start_date=model.start_date,
            due_date=model.due_date,
            next_payment_date=model.next_payment_date,
            end_date=model.end_date,
            total_installments=model.total_installments,
            paid_installments=model.paid_installments,
            installment_amount=model.installment_amount,
            minimum_payment=model.minimum_payment,
            minimum_payment_pct=model.minimum_payment_pct,
            is_active=model.is_active,
            is_closed=model.is_closed,
            closed_at=model.closed_at,
            avalanche_priority=model.avalanche_priority,
            notes=model.notes,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    async def add(
        self,
        user_id: int,
        name: str,
        institution: str,
        debt_type: str,
        original_amount: int,
        current_balance: int,
        ea_rate: Decimal,
        mv_rate: Decimal,
        daily_rate: Decimal,
        start_date: date,
        due_date: date,
        next_payment_date: date,
        monthly_fee: Optional[int] = None,
        insurance_fee: Optional[int] = None,
        end_date: Optional[date] = None,
        total_installments: Optional[int] = None,
        installment_amount: Optional[int] = None,
        minimum_payment: Optional[int] = None,
        minimum_payment_pct: Optional[Decimal] = None,
        avalanche_priority: int = 0,
        notes: Optional[str] = None,
    ) -> Debt:
        """Add a new debt record."""
        debt = DebtModel(
            user_id=user_id,
            name=name,
            institution=institution,
            debt_type=debt_type,
            original_amount=original_amount,
            current_balance=current_balance,
            ea_rate=ea_rate,
            mv_rate=mv_rate,
            daily_rate=daily_rate,
            monthly_fee=monthly_fee,
            insurance_fee=insurance_fee,
            start_date=datetime.combine(start_date, datetime.min.time()),
            due_date=due_date,
            next_payment_date=next_payment_date,
            end_date=end_date,
            total_installments=total_installments,
            paid_installments=0,
            installment_amount=installment_amount,
            minimum_payment=minimum_payment,
            minimum_payment_pct=minimum_payment_pct,
            is_active=True,
            is_closed=False,
            closed_at=None,
            avalanche_priority=avalanche_priority,
            notes=notes,
        )

        self.session.add(debt)
        await self.session.flush()
        await self.session.refresh(debt)

        return self._to_domain(debt)

    async def get_by_id(self, debt_id: int) -> Optional[Debt]:
        """Get debt by ID."""
        stmt = select(DebtModel).where(DebtModel.id == debt_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_domain(model)

    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Debt]:
        """Get all active debts for a specific month."""
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)

        stmt = (
            select(DebtModel)
            .where(
                DebtModel.user_id == user_id,
                DebtModel.is_active == True,  # noqa: E712
                DebtModel.next_payment_date >= start_date,
                DebtModel.next_payment_date < end_date,
            )
            .order_by(DebtModel.next_payment_date.asc())
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]

    async def get_active(self, user_id: int) -> Sequence[Debt]:
        """Get all active debts for a user."""
        stmt = (
            select(DebtModel)
            .where(
                DebtModel.user_id == user_id,
                DebtModel.is_active == True,  # noqa: E712
                DebtModel.is_closed == False,  # noqa: E712
            )
            .order_by(DebtModel.avalanche_priority.desc())
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]

    async def update(
        self,
        debt_id: int,
        **kwargs,
    ) -> Optional[Debt]:
        """Update a debt record."""
        stmt = select(DebtModel).where(DebtModel.id == debt_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        allowed_fields = {
            "name",
            "institution",
            "debt_type",
            "original_amount",
            "current_balance",
            "ea_rate",
            "mv_rate",
            "daily_rate",
            "monthly_fee",
            "insurance_fee",
            "due_date",
            "next_payment_date",
            "end_date",
            "total_installments",
            "paid_installments",
            "installment_amount",
            "minimum_payment",
            "minimum_payment_pct",
            "is_active",
            "is_closed",
            "closed_at",
            "avalanche_priority",
            "notes",
        }

        for key, value in kwargs.items():
            if key in allowed_fields and hasattr(model, key):
                setattr(model, key, value)

        await self.session.flush()
        await self.session.refresh(model)

        return self._to_domain(model)

    async def delete(self, debt_id: int) -> bool:
        """Delete a debt record."""
        stmt = select(DebtModel).where(DebtModel.id == debt_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return False

        await self.session.delete(model)
        await self.session.flush()

        return True

    async def get_total(self, user_id: int) -> int:
        """Get total debt balance for a user."""
        stmt = select(func.coalesce(func.sum(DebtModel.current_balance), 0)).where(
            DebtModel.user_id == user_id,
            DebtModel.is_active == True,  # noqa: E712
        )

        result = await self.session.execute(stmt)
        return result.scalar() or 0
