"""
Income service - thin over IncomeRepository with business logic validation.
"""

from collections.abc import Sequence
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from app.repositories.protocols import Income, IncomeRepository


class IncomeService:
    """Service for income operations."""

    def __init__(self, repo: IncomeRepository) -> None:
        self._repo = repo

    async def add_income(
        self,
        user_id: int,
        category: str,
        amount: int,
        description: str,
        date: date,
        source: str,
        exchange_rate: Decimal | None = None,
        currency: str = "COP",
        is_recurring: bool = False,
        frequency: str | None = None,
        expected_at: datetime | None = None,
        gmail_message_id: str | None = None,
        content_hash: str | None = None,
        notes: str | None = None,
    ) -> Income:
        """Add a new income record with validation."""
        if amount <= 0:
            raise ValueError("amount must be positive")
        if not category or not category.strip():
            raise ValueError("category is required")
        if not source or not source.strip():
            raise ValueError("source is required")

        return await self._repo.add(
            user_id=user_id,
            category=category.strip(),
            amount=amount,
            description=description or "",
            date=date,
            source=source.strip(),
            exchange_rate=exchange_rate,
            currency=currency,
            is_recurring=is_recurring,
            frequency=frequency,
            expected_at=expected_at,
            gmail_message_id=gmail_message_id,
            content_hash=content_hash,
            notes=notes,
        )

    async def get_income(self, income_id: int, user_id: int) -> Income | None:
        """Get income by ID, only if it belongs to the given user."""
        domain = await self._repo.get_by_id(income_id)
        if domain is None or domain.user_id != user_id:
            return None
        return domain

    async def get_monthly_incomes(
        self, user_id: int, year: int, month: int
    ) -> Sequence[Income]:
        """Get all incomes for a specific month."""
        return await self._repo.get_monthly(user_id, year, month)

    async def update_income(
        self, income_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> Income | None:
        """Update an income record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(income_id)
        if existing is None or existing.user_id != user_id:
            return None
        return await self._repo.update(income_id, **kwargs)

    async def delete_income(
        self, income_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> bool:
        """Delete an income record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(income_id)
        if existing is None or existing.user_id != user_id:
            return False
        return await self._repo.delete(income_id)

    async def get_total_income(
        self, user_id: int, start_date: date, end_date: date
    ) -> int:
        """Get total income for a date range."""
        return await self._repo.get_total(user_id, start_date, end_date)
