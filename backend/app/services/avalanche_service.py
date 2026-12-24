"""
Avalanche service - wraps pure functions from core.avalanche_strategy.

No repository dependency; operates on Debt domain models directly.
"""

from typing import cast

from app.core.avalanche_strategy import (
    AvalancheAnalysisResult,
    DebtDict,
    NextActionResult,
    get_next_avalanche_action,
    run_avalanche_analysis,
)
from app.repositories.protocols import Debt


class AvalancheService:
    """Service for debt avalanche strategy analysis."""

    def _debt_to_dict(self, debt: Debt) -> DebtDict:
        """Convert a Debt domain model to the dict format expected by avalanche functions."""
        return {
            "name": debt.name,
            "balance": debt.current_balance,
            "current_balance": debt.current_balance,
            "ea": float(debt.ea_rate),
            "interest_rate_ea": float(debt.ea_rate),
            "interest_rate_mv": float(debt.mv_rate),
            "monthly": debt.installment_amount or 0,
            "monthly_payment": debt.installment_amount or 0,
        }

    def analyze(
        self, debts: list[Debt], extra_monthly: int = 0
    ) -> AvalancheAnalysisResult:
        """Run avalanche analysis on a list of debts.

        Returns a comparison of minimums, snowball, and avalanche strategies.
        Returns empty dict if no debts provided.
        """
        if not debts:
            return cast(AvalancheAnalysisResult, {})

        debt_dicts = [self._debt_to_dict(d) for d in debts]
        return run_avalanche_analysis(debt_dicts, extra_monthly=extra_monthly)

    def next_action(
        self, debts: list[Debt], extra_monthly: int
    ) -> NextActionResult:
        """Return the next avalanche action: which debt receives extra payment."""
        if not debts:
            return {}

        debt_dicts = [self._debt_to_dict(d) for d in debts]
        return get_next_avalanche_action(debt_dicts, extra_monthly=extra_monthly)
