"""
SQL Implementation of IncomeRepository.

Uses SQLAlchemy 2.0 select() for queries.
Returns domain models, not ORM models.
"""

from datetime import date as date_cls, datetime
from decimal import Decimal
from typing import Optional, Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.income import Income as IncomeModel
from app.repositories.protocols import IncomeRepository, Income


class SQLIncomeRepo(IncomeRepository):
    """SQLAlchemy implementation of IncomeRepository."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    def _to_domain(self, model: IncomeModel) -> Income:
        """Convert ORM model to domain model."""
        return Income(
            id=model.id,
            user_id=model.user_id,
            amount=model.amount,
            exchange_rate=model.exchange_rate,
            currency=model.currency,
            description=model.description,
            category=model.category,
            source=model.source,
            is_recurring=model.is_recurring,
            frequency=model.frequency,
            received_at=model.received_at,
            expected_at=model.expected_at,
            gmail_message_id=model.gmail_message_id,
            content_hash=model.content_hash,
            notes=model.notes,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
    
    async def add(
        self,
        user_id: int,
        category: str,
        amount: int,
        description: str,
        date: date_cls,
        source: str,
        exchange_rate: Optional[Decimal] = None,
        currency: str = "COP",
        is_recurring: bool = False,
        frequency: Optional[str] = None,
        expected_at: Optional[datetime] = None,
        gmail_message_id: Optional[str] = None,
        content_hash: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Income:
        """Add a new income record."""
        received_at = datetime.combine(date, datetime.min.time())
        if expected_at is None:
            expected_at = received_at
        
        income = IncomeModel(
            user_id=user_id,
            amount=amount,
            exchange_rate=exchange_rate,
            currency=currency,
            description=description,
            category=category,
            source=source,
            is_recurring=is_recurring,
            frequency=frequency,
            received_at=received_at,
            expected_at=expected_at,
            gmail_message_id=gmail_message_id,
            content_hash=content_hash,
            notes=notes,
        )
        
        self.session.add(income)
        await self.session.flush()
        await self.session.refresh(income)
        
        return self._to_domain(income)
    
    async def get_by_id(self, income_id: int) -> Optional[Income]:
        """Get income by ID."""
        stmt = select(IncomeModel).where(IncomeModel.id == income_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model is None:
            return None
        
        return self._to_domain(model)
    
    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Income]:
        """Get all incomes for a specific month."""
        start_date = date_cls(year, month, 1)
        if month == 12:
            end_date = date_cls(year + 1, 1, 1)
        else:
            end_date = date_cls(year, month + 1, 1)
        
        stmt = (
            select(IncomeModel)
            .where(
                IncomeModel.user_id == user_id,
                IncomeModel.received_at >= start_date,
                IncomeModel.received_at < end_date,
            )
            .order_by(IncomeModel.received_at.desc())
        )
        
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        
        return [self._to_domain(m) for m in models]
    
    async def update(
        self,
        income_id: int,
        **kwargs,
    ) -> Optional[Income]:
        """Update an income record."""
        stmt = select(IncomeModel).where(IncomeModel.id == income_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model is None:
            return None
        
        # Update allowed fields
        allowed_fields = {
            "amount", "exchange_rate", "currency", "description", "category",
            "source", "is_recurring", "frequency", "expected_at",
            "gmail_message_id", "content_hash", "notes",
        }
        
        for key, value in kwargs.items():
            if key in allowed_fields and hasattr(model, key):
                setattr(model, key, value)
        
        await self.session.flush()
        await self.session.refresh(model)
        
        return self._to_domain(model)
    
    async def delete(self, income_id: int) -> bool:
        """Delete an income record."""
        stmt = select(IncomeModel).where(IncomeModel.id == income_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model is None:
            return False
        
        await self.session.delete(model)
        await self.session.flush()
        
        return True
    
    async def get_total(
        self,
        user_id: int,
        start_date: date_cls,
        end_date: date_cls,
    ) -> int:
        """Get total income for a date range."""
        stmt = (
            select(func.coalesce(func.sum(IncomeModel.amount), 0))
            .where(
                IncomeModel.user_id == user_id,
                IncomeModel.received_at >= start_date,
                IncomeModel.received_at <= end_date,
            )
        )
        
        result = await self.session.execute(stmt)
        return result.scalar() or 0
