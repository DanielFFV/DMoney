"""
Expense service - thin over ExpenseRepository with business logic validation.
"""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Any

from app.repositories.protocols import Expense, ExpenseRepository


class ExpenseService:
    """Service for expense operations."""

    def __init__(self, repo: ExpenseRepository) -> None:
        self._repo = repo

    async def add_expense(
        self,
        user_id: int,
        category: str,
        amount: int,
        description: str,
        date: date,
        merchant: str | None = None,
        exchange_rate: Decimal | None = None,
        currency: str = "COP",
        subcategory: str | None = None,
        payment_method: str | None = None,
        installments: int | None = None,
        current_installment: int | None = None,
        is_recurring: bool = False,
        frequency: str | None = None,
        gmail_message_id: str | None = None,
        content_hash: str | None = None,
        notes: str | None = None,
    ) -> Expense:
        """Add a new expense record with validation."""
        if amount <= 0:
            raise ValueError("amount must be positive")
        if not category or not category.strip():
            raise ValueError("category is required")

        return await self._repo.add(
            user_id=user_id,
            category=category.strip(),
            amount=amount,
            description=description or "",
            date=date,
            merchant=merchant,
            exchange_rate=exchange_rate,
            currency=currency,
            subcategory=subcategory,
            payment_method=payment_method,
            installments=installments,
            current_installment=current_installment,
            is_recurring=is_recurring,
            frequency=frequency,
            gmail_message_id=gmail_message_id,
            content_hash=content_hash,
            notes=notes,
        )

    async def get_expense(self, expense_id: int, user_id: int) -> Expense | None:
        """Get expense by ID, only if it belongs to the given user."""
        domain = await self._repo.get_by_id(expense_id)
        if domain is None or domain.user_id != user_id:
            return None
        return domain

    async def get_monthly_expenses(
        self, user_id: int, year: int, month: int
    ) -> Sequence[Expense]:
        """Get all expenses for a specific month."""
        return await self._repo.get_monthly(user_id, year, month)

    async def update_expense(
        self, expense_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> Expense | None:
        """Update an expense record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(expense_id)
        if existing is None or existing.user_id != user_id:
            return None
        return await self._repo.update(expense_id, **kwargs)

    async def delete_expense(
        self, expense_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> bool:
        """Delete an expense record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(expense_id)
        if existing is None or existing.user_id != user_id:
            return False
        return await self._repo.delete(expense_id)

    async def get_total_expense(
        self, user_id: int, start_date: date, end_date: date
    ) -> int:
        """Get total expenses for a date range."""
        return await self._repo.get_total(user_id, start_date, end_date)
