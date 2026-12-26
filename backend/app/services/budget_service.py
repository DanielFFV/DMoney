"""
Budget service - thin over BudgetRepository with business logic validation.
"""

from collections.abc import Sequence
from datetime import date
from typing import Any

from app.repositories.protocols import Budget, BudgetRepository


class BudgetService:
    """Service for budget operations."""

    def __init__(self, repo: BudgetRepository) -> None:
        self._repo = repo

    async def add_budget(
        self,
        user_id: int,
        period_start: date,
        period_end: date,
        category: str,
        allocated_amount: int,
        subcategory: str | None = None,
        alert_threshold_pct: int = 80,
        notes: str | None = None,
    ) -> Budget:
        """Add a new budget record with validation."""
        if not category or not category.strip():
            raise ValueError("category is required")
        if allocated_amount <= 0:
            raise ValueError("allocated_amount must be positive")
        if period_end < period_start:
            raise ValueError("period_end must be after period_start")

        return await self._repo.add(
            user_id=user_id,
            period_start=period_start,
            period_end=period_end,
            category=category.strip(),
            allocated_amount=allocated_amount,
            subcategory=subcategory,
            alert_threshold_pct=alert_threshold_pct,
            notes=notes,
        )

    async def get_budget(self, budget_id: int, user_id: int) -> Budget | None:
        """Get budget by ID, only if it belongs to the given user."""
        domain = await self._repo.get_by_id(budget_id)
        if domain is None or domain.user_id != user_id:
            return None
        return domain

    async def get_monthly_budgets(
        self, user_id: int, year: int, month: int
    ) -> Sequence[Budget]:
        """Get all budgets for a specific month."""
        return await self._repo.get_monthly(user_id, year, month)

    async def get_budget_by_period_category(
        self,
        user_id: int,
        period_start: date,
        category: str,
        subcategory: str | None = None,
    ) -> Budget | None:
        """Get budget for a specific period and category."""
        return await self._repo.get_by_period_category(
            user_id, period_start, category, subcategory
        )

    async def update_budget(
        self, budget_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> Budget | None:
        """Update a budget record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(budget_id)
        if existing is None or existing.user_id != user_id:
            return None
        return await self._repo.update(budget_id, **kwargs)

    async def delete_budget(
        self, budget_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> bool:
        """Delete a budget record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(budget_id)
        if existing is None or existing.user_id != user_id:
            return False
        return await self._repo.delete(budget_id)

    async def get_total_allocated(
        self, user_id: int, period_start: date, period_end: date
    ) -> int:
        """Get total allocated budget for a period."""
        return await self._repo.get_total_allocated(user_id, period_start, period_end)

    def budget_alert_status(self, budget: Budget) -> str | None:
        """Return the alert status for a budget.

        Returns ``"EXCEEDED"`` when spent is at or above 100% of the limit,
        ``"WARNING"`` when spent is at or above the budget's alert threshold
        (default 80%), and ``None`` when the budget is within its limit.
        """
        if budget.allocated_amount <= 0:
            return None
        spent = budget.spent_amount
        allocated = budget.allocated_amount
        # Integer cross-multiplication avoids float division precision issues
        # at exact thresholds (e.g. 23/20 vs 115 -> 114.9999... < 115).
        # `percentage` is a display-only field computed in alert_service.py.
        if spent * 100 >= allocated * 100:
            return "EXCEEDED"
        if spent * 100 >= allocated * budget.alert_threshold_pct:
            return "WARNING"
        return None
