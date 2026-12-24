"""
Investment service - thin over InvestmentRepository with business logic validation.
"""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Any

from app.repositories.protocols import Investment, InvestmentRepository


class InvestmentService:
    """Service for investment operations."""

    def __init__(self, repo: InvestmentRepository) -> None:
        self._repo = repo

    async def add_investment(
        self,
        user_id: int,
        name: str,
        institution: str,
        investment_type: str,
        invested_amount: int,
        current_value: int,
        start_date: date,
        ea_return: Decimal | None = None,
        mv_return: Decimal | None = None,
        maturity_date: date | None = None,
        is_liquid: bool = True,
        notes: str | None = None,
    ) -> Investment:
        """Add a new investment record with validation."""
        if not name or not name.strip():
            raise ValueError("name is required")
        if invested_amount <= 0:
            raise ValueError("invested_amount must be positive")
        if current_value < 0:
            raise ValueError("current_value must be non-negative")

        return await self._repo.add(
            user_id=user_id,
            name=name.strip(),
            institution=institution.strip(),
            investment_type=investment_type,
            invested_amount=invested_amount,
            current_value=current_value,
            start_date=start_date,
            ea_return=ea_return,
            mv_return=mv_return,
            maturity_date=maturity_date,
            is_liquid=is_liquid,
            notes=notes,
        )

    async def get_investment(
        self, investment_id: int, user_id: int
    ) -> Investment | None:
        """Get investment by ID, only if it belongs to the given user."""
        domain = await self._repo.get_by_id(investment_id)
        if domain is None or domain.user_id != user_id:
            return None
        return domain

    async def get_monthly_investments(
        self, user_id: int, year: int, month: int
    ) -> Sequence[Investment]:
        """Get all active investments for a specific month."""
        return await self._repo.get_monthly(user_id, year, month)

    async def get_active_investments(self, user_id: int) -> Sequence[Investment]:
        """Get all active investments for a user."""
        return await self._repo.get_active(user_id)

    async def update_investment(
        self, investment_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> Investment | None:
        """Update an investment record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(investment_id)
        if existing is None or existing.user_id != user_id:
            return None
        return await self._repo.update(investment_id, **kwargs)

    async def delete_investment(
        self, investment_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> bool:
        """Delete an investment record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(investment_id)
        if existing is None or existing.user_id != user_id:
            return False
        return await self._repo.delete(investment_id)

    async def get_total_investment_value(self, user_id: int) -> int:
        """Get total investment value for a user."""
        return await self._repo.get_total_value(user_id)
