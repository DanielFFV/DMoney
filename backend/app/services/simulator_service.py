"""
Purchase simulator (Task 5.3).

Simula una compra hipotética para un mes dado y determina si es asequible
dado el flujo de caja proyectado, los presupuestos por categoría y el umbral
de compra de alto monto.

Depende de:
- Task 2.2 (CashFlowService) para la proyección de flujo de caja y el free_cash.
- Task 5.1 (umbral HIGH_PURCHASE_THRESHOLD de AlertService) para la alerta
  de compra de alto monto.
"""

from datetime import date
from typing import Any

from app.services.alert_service import HIGH_PURCHASE_THRESHOLD
from app.services.budget_service import BudgetService
from app.services.cash_flow_service import CashFlowService


class SimulatorService:
    """Service for purchase simulation against projected cash flow."""

    def __init__(
        self,
        cash_flow_service: CashFlowService,
        budget_service: BudgetService | None = None,
    ) -> None:
        self._cash_flow_service = cash_flow_service
        self._budget_service = budget_service

    async def simulate_purchase(
        self,
        user_id: int,
        amount: int,
        category: str,
        month: int,
        year: int,
        payday: int = 1,
    ) -> dict[str, Any]:
        """Simula una compra y determina si es asequible para el mes.

        Pasos:
        1. Valida que el monto sea positivo y la categoría no vacía.
        2. Obtiene el ``free_cash`` proyectado del mes.
        3. Compara el monto contra el ``free_cash`` (``affordable``).
        4. Evalúa el umbral de compra de alto monto (alerta ``high_purchase``).
        5. Evalúa si la compra excede el presupuesto de la categoría
           (alerta ``budget``, cuando hay presupuesto configurado).

        Devuelve un diccionario con ``affordable``, ``can_proceed``,
        ``free_cash_before``, ``free_cash_after``, y una lista de
        ``warnings``.
        """
        if amount <= 0:
            raise ValueError("amount must be positive")
        if not category or not category.strip():
            raise ValueError("category is required")

        category = category.strip()

        # Proyección de flujo de caja para el mes (mes antes que año).
        projection = await self._cash_flow_service.cash_flow_projection(
            user_id, month, year, payday
        )
        free_cash_before = projection["free_cash"]
        free_cash_after = free_cash_before - amount
        affordable = amount <= free_cash_before

        warnings: list[dict[str, Any]] = []

        # Alerta de compra de alto monto (Task 5.1).
        if amount > HIGH_PURCHASE_THRESHOLD:
            warnings.append(
                {
                    "kind": "high_purchase",
                    "status": "WARNING",
                    "category": category,
                    "message": (
                        f"Compra única alta de {amount:,} COP en '{category}' "
                        f"supera el umbral de {HIGH_PURCHASE_THRESHOLD:,} COP."
                    ),
                    "amount": amount,
                    "limit": HIGH_PURCHASE_THRESHOLD,
                    "percentage": None,
                }
            )

        # Alerta de presupuesto por categoría (Task 5.1).
        budget_warning = await self._budget_warning_for_category(
            user_id, category, amount, year, month
        )
        if budget_warning is not None:
            warnings.append(budget_warning)

        return {
            "user_id": user_id,
            "amount": amount,
            "category": category,
            "month": month,
            "year": year,
            "affordable": affordable,
            "can_proceed": affordable,
            "free_cash_before": free_cash_before,
            "free_cash_after": free_cash_after,
            "warnings": warnings,
        }

    async def _budget_warning_for_category(
        self,
        user_id: int,
        category: str,
        amount: int,
        year: int,
        month: int,
    ) -> dict[str, Any] | None:
        """Evalúa si la compra excede el presupuesto de la categoría.

        Requiere un :class:`BudgetService` configurado. Devuelve ``None`` cuando
        no hay presupuesto para la categoría o la compra no lo excede.
        """
        if self._budget_service is None:
            return None

        period_start = date(year, month, 1)
        budget = await self._budget_service.get_budget_by_period_category(
            user_id, period_start, category
        )

        if budget is None:
            return None

        projected_spent = budget.spent_amount + amount
        if budget.allocated_amount > 0 and projected_spent > budget.allocated_amount:
            pct = projected_spent / budget.allocated_amount * 100
            return {
                "kind": "budget",
                "status": "EXCEEDED",
                "category": category,
                "message": (
                    f"La compra de {amount:,} COP llevaría '{category}' a "
                    f"{projected_spent:,} COP, excediendo el presupuesto de "
                    f"{budget.allocated_amount:,} COP ({pct:.0f}%)."
                ),
                "amount": amount,
                "limit": budget.allocated_amount,
                "percentage": round(pct, 2),
            }
        return None
