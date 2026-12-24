"""
SQL Implementation of ExpenseRepository.

Uses SQLAlchemy 2.0 select() for queries.
Returns domain models, not ORM models.
"""

from datetime import date as date_cls, datetime
from decimal import Decimal
from typing import Optional, Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.expense import Expense as ExpenseModel
from app.repositories.protocols import ExpenseRepository, Expense


class SQLExpenseRepo(ExpenseRepository):
    """SQLAlchemy implementation of ExpenseRepository."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    def _to_domain(self, model: ExpenseModel) -> Expense:
        """Convert ORM model to domain model."""
        return Expense(
            id=model.id,
            user_id=model.user_id,
            amount=model.amount,
            exchange_rate=model.exchange_rate,
            currency=model.currency,
            description=model.description,
            category=model.category,
            subcategory=model.subcategory,
            merchant=model.merchant,
            payment_method=model.payment_method,
            installments=model.installments,
            current_installment=model.current_installment,
            is_recurring=model.is_recurring,
            frequency=model.frequency,
            spent_at=model.spent_at,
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
        merchant: Optional[str] = None,
        exchange_rate: Optional[Decimal] = None,
        currency: str = "COP",
        subcategory: Optional[str] = None,
        payment_method: Optional[str] = None,
        installments: Optional[int] = None,
        current_installment: Optional[int] = None,
        is_recurring: bool = False,
        frequency: Optional[str] = None,
        gmail_message_id: Optional[str] = None,
        content_hash: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Expense:
        """Add a new expense record."""
        spent_at = datetime.combine(date, datetime.min.time())
        
        expense = ExpenseModel(
            user_id=user_id,
            amount=amount,
            exchange_rate=exchange_rate,
            currency=currency,
            description=description,
            category=category,
            subcategory=subcategory,
            merchant=merchant,
            payment_method=payment_method,
            installments=installments,
            current_installment=current_installment,
            is_recurring=is_recurring,
            frequency=frequency,
            spent_at=spent_at,
            gmail_message_id=gmail_message_id,
            content_hash=content_hash,
            notes=notes,
        )
        
        self.session.add(expense)
        await self.session.flush()
        await self.session.refresh(expense)
        
        return self._to_domain(expense)
    
    async def get_by_id(self, expense_id: int) -> Optional[Expense]:
        """Get expense by ID."""
        stmt = select(ExpenseModel).where(ExpenseModel.id == expense_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model is None:
            return None
        
        return self._to_domain(model)
    
    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Expense]:
        """Get all expenses for a specific month."""
        start_date = date_cls(year, month, 1)
        if month == 12:
            end_date = date_cls(year + 1, 1, 1)
        else:
            end_date = date_cls(year, month + 1, 1)
        
        stmt = (
            select(ExpenseModel)
            .where(
                ExpenseModel.user_id == user_id,
                ExpenseModel.spent_at >= start_date,
                ExpenseModel.spent_at < end_date,
            )
            .order_by(ExpenseModel.spent_at.desc())
        )
        
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        
        return [self._to_domain(m) for m in models]
    
    async def update(
        self,
        expense_id: int,
        **kwargs,
    ) -> Optional[Expense]:
        """Update an expense record."""
        stmt = select(ExpenseModel).where(ExpenseModel.id == expense_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model is None:
            return None
        
        allowed_fields = {
            "amount", "exchange_rate", "currency", "description", "category",
            "subcategory", "merchant", "payment_method", "installments",
            "current_installment", "is_recurring", "frequency",
            "gmail_message_id", "content_hash", "notes",
        }
        
        for key, value in kwargs.items():
            if key in allowed_fields and hasattr(model, key):
                setattr(model, key, value)
        
        await self.session.flush()
        await self.session.refresh(model)
        
        return self._to_domain(model)
    
    async def delete(self, expense_id: int) -> bool:
        """Delete an expense record."""
        stmt = select(ExpenseModel).where(ExpenseModel.id == expense_id)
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
        """Get total expenses for a date range."""
        stmt = (
            select(func.coalesce(func.sum(ExpenseModel.amount), 0))
            .where(
                ExpenseModel.user_id == user_id,
                ExpenseModel.spent_at >= start_date,
                ExpenseModel.spent_at <= end_date,
            )
        )
        
        result = await self.session.execute(stmt)
        return result.scalar() or 0
