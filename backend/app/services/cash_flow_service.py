"""
Cash flow service - thin over CashFlowRepository with business logic validation.
"""

from collections.abc import Sequence
from datetime import date, datetime
from typing import Any

from app.repositories.protocols import CashFlow, CashFlowRepository


class CashFlowService:
    """Service for cash flow operations."""

    def __init__(self, repo: CashFlowRepository) -> None:
        self._repo = repo

    async def add_cash_flow(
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
        confirmed_at: datetime | None = None,
        source_type: str | None = None,
        source_id: int | None = None,
        notes: str | None = None,
    ) -> CashFlow:
        """Add a new cash flow record with validation."""
        if not category or not category.strip():
            raise ValueError("category is required")
        if not description or not description.strip():
            raise ValueError("description is required")

        return await self._repo.add(
            user_id=user_id,
            projection_date=projection_date,
            flow_type=flow_type,
            category=category.strip(),
            description=description.strip(),
            amount=amount,
            running_balance=running_balance,
            is_projected=is_projected,
            is_confirmed=is_confirmed,
            confirmed_at=confirmed_at,
            source_type=source_type,
            source_id=source_id,
            notes=notes,
        )

    async def get_cash_flow(self, cash_flow_id: int) -> CashFlow | None:
        """Get cash flow by ID."""
        return await self._repo.get_by_id(cash_flow_id)

    async def get_monthly_cash_flows(
        self, user_id: int, year: int, month: int
    ) -> Sequence[CashFlow]:
        """Get all cash flows for a specific month."""
        return await self._repo.get_monthly(user_id, year, month)

    async def get_cash_flows_by_date_range(
        self, user_id: int, start_date: date, end_date: date
    ) -> Sequence[CashFlow]:
        """Get cash flows for a date range."""
        return await self._repo.get_by_date_range(user_id, start_date, end_date)

    async def get_cash_flows_by_source(
        self, source_type: str, source_id: int
    ) -> Sequence[CashFlow]:
        """Get cash flows by source entity."""
        return await self._repo.get_by_source(source_type, source_id)

    async def update_cash_flow(
        self, cash_flow_id: int, **kwargs: dict[str, Any]
    ) -> CashFlow | None:
        """Update a cash flow record."""
        return await self._repo.update(cash_flow_id, **kwargs)

    async def delete_cash_flow(
        self, cash_flow_id: int, **kwargs: dict[str, Any]
    ) -> bool:
        """Delete a cash flow record."""
        return await self._repo.delete(cash_flow_id)

    async def get_latest_balance(self, user_id: int) -> int:
        """Get latest running balance for a user."""
        return await self._repo.get_latest_balance(user_id)
