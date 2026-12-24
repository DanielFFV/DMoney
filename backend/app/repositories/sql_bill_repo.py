"""
SQL Implementation of BillRepository.

Uses SQLAlchemy 2.0 select() for queries.
Returns domain models, not ORM models.
"""

from datetime import date
from typing import Optional, Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.bill import Bill as BillModel
from app.repositories.protocols import BillRepository, Bill


class SQLBillRepo(BillRepository):
    """SQLAlchemy implementation of BillRepository."""

    def __init__(self, session: AsyncSession):
        self.session = session

    def _to_domain(self, model: BillModel) -> Bill:
        """Convert ORM model to domain model."""
        return Bill(
            id=model.id,
            user_id=model.user_id,
            name=model.name,
            provider=model.provider,
            bill_type=model.bill_type,
            amount=model.amount,
            currency=model.currency,
            billing_cycle_start=model.billing_cycle_start,
            billing_cycle_end=model.billing_cycle_end,
            due_date=model.due_date,
            frequency=model.frequency,
            is_active=model.is_active,
            is_paid=model.is_paid,
            paid_at=model.paid_at,
            paid_amount=model.paid_amount,
            payment_method=model.payment_method,
            auto_pay=model.auto_pay,
            reminder_days_before=model.reminder_days_before,
            reminder_sent=model.reminder_sent,
            gmail_message_id=model.gmail_message_id,
            content_hash=model.content_hash,
            notes=model.notes,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    async def add(
        self,
        user_id: int,
        name: str,
        provider: str,
        bill_type: str,
        amount: int,
        billing_cycle_start: date,
        billing_cycle_end: date,
        due_date: date,
        frequency: str = "monthly",
        currency: str = "COP",
        is_active: bool = True,
        payment_method: Optional[str] = None,
        auto_pay: bool = False,
        reminder_days_before: int = 3,
        gmail_message_id: Optional[str] = None,
        content_hash: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Bill:
        """Add a new bill record."""
        bill = BillModel(
            user_id=user_id,
            name=name,
            provider=provider,
            bill_type=bill_type,
            amount=amount,
            currency=currency,
            billing_cycle_start=billing_cycle_start,
            billing_cycle_end=billing_cycle_end,
            due_date=due_date,
            frequency=frequency,
            is_active=is_active,
            is_paid=False,
            paid_at=None,
            paid_amount=None,
            payment_method=payment_method,
            auto_pay=auto_pay,
            reminder_days_before=reminder_days_before,
            reminder_sent=False,
            gmail_message_id=gmail_message_id,
            content_hash=content_hash,
            notes=notes,
        )

        self.session.add(bill)
        await self.session.flush()
        await self.session.refresh(bill)

        return self._to_domain(bill)

    async def get_by_id(self, bill_id: int) -> Optional[Bill]:
        """Get bill by ID."""
        stmt = select(BillModel).where(BillModel.id == bill_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_domain(model)

    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Bill]:
        """Get all bills for a specific month."""
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)

        stmt = (
            select(BillModel)
            .where(
                BillModel.user_id == user_id,
                BillModel.due_date >= start_date,
                BillModel.due_date < end_date,
            )
            .order_by(BillModel.due_date.asc())
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]

    async def get_upcoming(self, user_id: int, days: int = 30) -> Sequence[Bill]:
        """Get upcoming bills within specified days."""
        today = date.today()
        end_date = date.fromordinal(today.toordinal() + days)

        stmt = (
            select(BillModel)
            .where(
                BillModel.user_id == user_id,
                BillModel.is_active == True,  # noqa: E712
                BillModel.is_paid == False,  # noqa: E712
                BillModel.due_date >= today,
                BillModel.due_date <= end_date,
            )
            .order_by(BillModel.due_date.asc())
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]

    async def get_active(self, user_id: int) -> Sequence[Bill]:
        """Get all active bills for a user."""
        stmt = (
            select(BillModel)
            .where(
                BillModel.user_id == user_id,
                BillModel.is_active == True,  # noqa: E712
            )
            .order_by(BillModel.due_date.asc())
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]

    async def update(
        self,
        bill_id: int,
        **kwargs,
    ) -> Optional[Bill]:
        """Update a bill record."""
        stmt = select(BillModel).where(BillModel.id == bill_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        allowed_fields = {
            "name",
            "provider",
            "bill_type",
            "amount",
            "currency",
            "billing_cycle_start",
            "billing_cycle_end",
            "due_date",
            "frequency",
            "is_active",
            "is_paid",
            "paid_at",
            "paid_amount",
            "payment_method",
            "auto_pay",
            "reminder_days_before",
            "reminder_sent",
            "gmail_message_id",
            "content_hash",
            "notes",
        }

        for key, value in kwargs.items():
            if key in allowed_fields and hasattr(model, key):
                setattr(model, key, value)

        await self.session.flush()
        await self.session.refresh(model)

        return self._to_domain(model)

    async def delete(self, bill_id: int) -> bool:
        """Delete a bill record."""
        stmt = select(BillModel).where(BillModel.id == bill_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return False

        await self.session.delete(model)
        await self.session.flush()

        return True

    async def get_total_due(
        self,
        user_id: int,
        start_date: date,
        end_date: date,
    ) -> int:
        """Get total amount due for a date range."""
        stmt = select(func.coalesce(func.sum(BillModel.amount), 0)).where(
            BillModel.user_id == user_id,
            BillModel.is_paid == False,  # noqa: E712
            BillModel.due_date >= start_date,
            BillModel.due_date <= end_date,
        )

        result = await self.session.execute(stmt)
        return result.scalar() or 0
