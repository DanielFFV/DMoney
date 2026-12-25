"""
Alert service - budget consumption and purchase alerts.

Produces alerts for:
- budget consumption at 80% (warning) and 100%+ (exceeded)
- high single purchases above a configurable threshold
- high installment interest relative to a debt balance
"""

from collections.abc import Sequence
from decimal import Decimal

from app.repositories.protocols import (
    Alert,
    Budget,
    DebtRepository,
)
from app.services.budget_service import BudgetService

# Configurable thresholds (COP unless noted).
HIGH_PURCHASE_THRESHOLD = 500_000
"""Single purchase amount above which a high-purchase alert is raised."""

INSTALLMENT_INTEREST_ALERT_PCT = Decimal("0.10")
"""Installment interest above this share of the balance triggers an alert."""


class AlertService:
    """Service for budget, high-purchase and installment-interest alerts."""

    def __init__(
        self,
        user_id: int,
        budget_service: BudgetService,
        debt_repo: DebtRepository,
    ) -> None:
        self._user_id = user_id
        self._budget_service = budget_service
        self._debt_repo = debt_repo

    async def check_budget_alerts(self, month: int, year: int) -> list[Alert]:
        """Check every monthly budget for 80% warning and 100% exceeded.

        Returns one :class:`Alert` per budget that has reached its alert
        threshold (``WARNING``) or been fully consumed (``EXCEEDED``).
        """
        budgets: Sequence[Budget] = await self._budget_service.get_monthly_budgets(
            self._user_id, year, month
        )
        alerts: list[Alert] = []
        for budget in budgets:
            status = self._budget_service.budget_alert_status(budget)
            if status is None:
                continue
            percentage = (
                budget.spent_amount / budget.allocated_amount * 100
                if budget.allocated_amount > 0
                else 0.0
            )
            alerts.append(
                Alert(
                    kind="budget",
                    status=status,
                    category=budget.category,
                    message=(
                        f"Presupuesto '{budget.category}' al {percentage:.0f}% ({status.lower()})."
                    ),
                    amount=budget.spent_amount,
                    limit=budget.allocated_amount,
                    percentage=round(percentage, 2),
                )
            )
        return alerts

    def check_high_purchase(self, amount: int, category: str) -> Alert | None:
        """Alert when a single purchase exceeds the high-purchase threshold.

        Returns ``None`` when the purchase is below the threshold or the
        amount is not positive.
        """
        if amount <= 0:
            return None
        if amount > HIGH_PURCHASE_THRESHOLD:
            return Alert(
                kind="high_purchase",
                status="WARNING",
                category=category,
                message=(
                    f"Compra única alta de {amount:,} COP en '{category}' "
                    f"supera el umbral de {HIGH_PURCHASE_THRESHOLD:,} COP."
                ),
                amount=amount,
                limit=HIGH_PURCHASE_THRESHOLD,
                percentage=None,
            )
        return None

    async def check_installment_interest(self, debt_id: int, installments: int) -> Alert | None:
        """Warn when installment interest on a debt is high vs. its balance.

        Uses the debt's MV rate (Davibank cost model parameters) to estimate
        total interest over ``installments`` months and raises a warning when
        it exceeds 10% of the current balance. Returns ``None`` when the debt
        does not exist, does not belong to the user, or interest is low.
        """
        if installments <= 0:
            return None
        debt = await self._debt_repo.get_by_id(debt_id)
        if debt is None or debt.user_id != self._user_id:
            return None
        if debt.current_balance <= 0 or debt.mv_rate <= 0:
            return None

        monthly_interest = Decimal(debt.current_balance) * debt.mv_rate
        total_interest = monthly_interest * installments
        threshold = Decimal(debt.current_balance) * INSTALLMENT_INTEREST_ALERT_PCT

        if total_interest > threshold:
            percentage = total_interest / Decimal(debt.current_balance) * 100
            return Alert(
                kind="installment_interest",
                status="WARNING",
                category=debt.name,
                message=(
                    f"Interés de cuotas ({installments}) para '{debt.name}' "
                    f"aprox. {total_interest:,.0f} COP "
                    f"({percentage:.1f}% del saldo)."
                ),
                amount=int(total_interest),
                limit=debt.current_balance,
                percentage=float(round(percentage, 2)),
            )
        return None
