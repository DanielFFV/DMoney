"""
Debt service - thin over DebtRepository with business logic validation.
"""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Any

from app.repositories.protocols import Debt, DebtRepository


class DebtService:
    """Service for debt operations."""

    def __init__(self, repo: DebtRepository) -> None:
        self._repo = repo

    async def add_debt(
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
        monthly_fee: int | None = None,
        insurance_fee: int | None = None,
        end_date: date | None = None,
        total_installments: int | None = None,
        installment_amount: int | None = None,
        minimum_payment: int | None = None,
        minimum_payment_pct: Decimal | None = None,
        avalanche_priority: int = 0,
        notes: str | None = None,
    ) -> Debt:
        """Add a new debt record with validation."""
        if not name or not name.strip():
            raise ValueError("name is required")
        if original_amount <= 0:
            raise ValueError("original_amount must be positive")
        if current_balance <= 0:
            raise ValueError("current_balance must be positive")
        if ea_rate < 0 or ea_rate > 1:
            raise ValueError("ea_rate must be between 0 and 1")
        if mv_rate < 0 or mv_rate > 1:
            raise ValueError("mv_rate must be between 0 and 1")
        if daily_rate < 0 or daily_rate > 1:
            raise ValueError("daily_rate must be between 0 and 1")
        if due_date < start_date:
            raise ValueError("due_date must be after start_date")
        if next_payment_date < start_date:
            raise ValueError("next_payment_date must be after start_date")

        return await self._repo.add(
            user_id=user_id,
            name=name.strip(),
            institution=institution.strip(),
            debt_type=debt_type,
            original_amount=original_amount,
            current_balance=current_balance,
            ea_rate=ea_rate,
            mv_rate=mv_rate,
            daily_rate=daily_rate,
            start_date=start_date,
            due_date=due_date,
            next_payment_date=next_payment_date,
            monthly_fee=monthly_fee,
            insurance_fee=insurance_fee,
            end_date=end_date,
            total_installments=total_installments,
            installment_amount=installment_amount,
            minimum_payment=minimum_payment,
            minimum_payment_pct=minimum_payment_pct,
            avalanche_priority=avalanche_priority,
            notes=notes,
        )

    async def get_debt(self, debt_id: int, user_id: int) -> Debt | None:
        """Get debt by ID, only if it belongs to the given user."""
        domain = await self._repo.get_by_id(debt_id)
        if domain is None or domain.user_id != user_id:
            return None
        return domain

    async def get_monthly_debts(
        self, user_id: int, year: int, month: int
    ) -> Sequence[Debt]:
        """Get all active debts for a specific month."""
        return await self._repo.get_monthly(user_id, year, month)

    async def get_active_debts(self, user_id: int) -> Sequence[Debt]:
        """Get all active debts for a user."""
        return await self._repo.get_active(user_id)

    async def update_debt(
        self, debt_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> Debt | None:
        """Update a debt record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(debt_id)
        if existing is None or existing.user_id != user_id:
            return None
        return await self._repo.update(debt_id, **kwargs)

    async def delete_debt(
        self, debt_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> bool:
        """Delete a debt record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(debt_id)
        if existing is None or existing.user_id != user_id:
            return False
        return await self._repo.delete(debt_id)

    async def get_total_debt(self, user_id: int) -> int:
        """Get total debt balance for a user."""
        return await self._repo.get_total(user_id)
