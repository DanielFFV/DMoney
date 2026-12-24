"""
Bill service - thin over BillRepository with business logic validation.
"""

from collections.abc import Sequence
from datetime import date
from typing import Any

from app.repositories.protocols import Bill, BillRepository


class BillService:
    """Service for bill operations."""

    def __init__(self, repo: BillRepository) -> None:
        self._repo = repo

    async def add_bill(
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
        payment_method: str | None = None,
        auto_pay: bool = False,
        reminder_days_before: int = 3,
        gmail_message_id: str | None = None,
        content_hash: str | None = None,
        notes: str | None = None,
    ) -> Bill:
        """Add a new bill record with validation."""
        if not name or not name.strip():
            raise ValueError("name is required")
        if not provider or not provider.strip():
            raise ValueError("provider is required")
        if amount <= 0:
            raise ValueError("amount must be positive")

        return await self._repo.add(
            user_id=user_id,
            name=name.strip(),
            provider=provider.strip(),
            bill_type=bill_type,
            amount=amount,
            billing_cycle_start=billing_cycle_start,
            billing_cycle_end=billing_cycle_end,
            due_date=due_date,
            frequency=frequency,
            currency=currency,
            is_active=is_active,
            payment_method=payment_method,
            auto_pay=auto_pay,
            reminder_days_before=reminder_days_before,
            gmail_message_id=gmail_message_id,
            content_hash=content_hash,
            notes=notes,
        )

    async def get_bill(self, bill_id: int, user_id: int) -> Bill | None:
        """Get bill by ID, only if it belongs to the given user."""
        domain = await self._repo.get_by_id(bill_id)
        if domain is None or domain.user_id != user_id:
            return None
        return domain

    async def get_monthly_bills(
        self, user_id: int, year: int, month: int
    ) -> Sequence[Bill]:
        """Get all bills for a specific month."""
        return await self._repo.get_monthly(user_id, year, month)

    async def get_upcoming_bills(
        self, user_id: int, days: int = 30
    ) -> Sequence[Bill]:
        """Get upcoming bills within specified days."""
        return await self._repo.get_upcoming(user_id, days)

    async def get_active_bills(self, user_id: int) -> Sequence[Bill]:
        """Get all active bills for a user."""
        return await self._repo.get_active(user_id)

    async def update_bill(
        self, bill_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> Bill | None:
        """Update a bill record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(bill_id)
        if existing is None or existing.user_id != user_id:
            return None
        return await self._repo.update(bill_id, **kwargs)

    async def delete_bill(
        self, bill_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> bool:
        """Delete a bill record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(bill_id)
        if existing is None or existing.user_id != user_id:
            return False
        return await self._repo.delete(bill_id)

    async def get_total_due(
        self, user_id: int, start_date: date, end_date: date
    ) -> int:
        """Get total amount due for a date range."""
        return await self._repo.get_total_due(user_id, start_date, end_date)
