"""
Router de estrategia avalanche (Task 2.3).

Endpoints montados bajo /api/v1/avalanche.
Router fino: solo validación, delega en AvalancheService.
"""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, status
from pydantic import BaseModel, Field

from app.api.dependencies import CurrentUser
from app.repositories.protocols import Debt
from app.services.avalanche_service import AvalancheService

router = APIRouter()


class AvalancheDebtInput(BaseModel):
    """Datos mínimos de una deuda para el análisis de avalanche."""

    name: str = Field(min_length=1, max_length=200)
    current_balance: int = Field(gt=0, description="Saldo actual en COP")
    ea_rate: Decimal = Field(ge=0, le=1, description="Tasa efectiva anual (0-1)")
    mv_rate: Decimal = Field(ge=0, le=1, description="Tasa mensual vigente (0-1)")
    monthly_payment: int = Field(ge=0, description="Pago mensual en COP")


class AvalancheAnalyzeRequest(BaseModel):
    debts: list[AvalancheDebtInput] = Field(min_length=1)
    extra_monthly: int = Field(
        default=0, ge=0, description="Pago extra mensual en COP"
    )


def _to_debt_domain(data: AvalancheDebtInput, user_id: int) -> Debt:
    """Construye un dominio Debt ligero a partir de la entrada de la API.

    Solo los campos usados por el análisis de avalanche son significativos
    (name, current_balance, ea_rate, mv_rate, installment_amount); el resto
    se rellena con valores por defecto neutros.
    """
    today = datetime.now(UTC).date()
    now = datetime.now(UTC)
    return Debt(
        id=0,
        user_id=user_id,
        name=data.name,
        institution="",
        debt_type="",
        original_amount=data.current_balance,
        current_balance=data.current_balance,
        ea_rate=data.ea_rate,
        mv_rate=data.mv_rate,
        daily_rate=data.mv_rate / Decimal(30),
        monthly_fee=None,
        insurance_fee=None,
        start_date=datetime.combine(today, datetime.min.time()),
        due_date=today,
        next_payment_date=today,
        end_date=None,
        total_installments=None,
        paid_installments=0,
        installment_amount=data.monthly_payment,
        minimum_payment=None,
        minimum_payment_pct=None,
        is_active=True,
        is_closed=False,
        closed_at=None,
        avalanche_priority=0,
        notes=None,
        created_at=now,
        updated_at=now,
    )


@router.post("/analyze", status_code=status.HTTP_200_OK)
async def analyze_avalanche(
    data: AvalancheAnalyzeRequest,
    current_user: CurrentUser,
) -> dict[str, Any]:
    """Ejecuta el análisis de avalanche sobre una lista de deudas."""
    service = AvalancheService()
    debts = [_to_debt_domain(d, current_user.id) for d in data.debts]
    return service.analyze(debts, extra_monthly=data.extra_monthly)


@router.post("/next_action", status_code=status.HTTP_200_OK)
async def next_avalanche_action(
    data: AvalancheAnalyzeRequest,
    current_user: CurrentUser,
) -> dict[str, Any]:
    """Devuelve la siguiente acción de avalanche (qué deuda recibe el pago extra)."""
    service = AvalancheService()
    debts = [_to_debt_domain(d, current_user.id) for d in data.debts]
    return service.next_action(debts, extra_monthly=data.extra_monthly)
