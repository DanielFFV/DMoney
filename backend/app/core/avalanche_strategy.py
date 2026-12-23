"""
Estrategia avalancha de deudas - Funciones puras.

Orden óptimo: pagar mínimos en todas las deudas y destinar
el excedente mensual a la deuda con mayor tasa EA primero.
Compara contra el método bola de nieve (menor saldo primero)
y contra pagar solo mínimos.
"""

import copy
from collections.abc import Callable
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Literal, TypedDict

from app.core.financial_calc import ea_to_mv


class DebtDict(TypedDict, total=False):
    """Estructura de diccionario para una deuda."""
    name: str
    balance: int
    current_balance: int
    ea: float
    interest_rate_ea: float
    interest_rate_mv: float
    monthly: int
    monthly_payment: int


class TimelineEntry(TypedDict):
    """Entrada del timeline de simulación."""
    month: int
    interest: int
    balances: dict[str, int]


class SimulationResult(TypedDict):
    """Resultado de una simulación."""
    months: int
    years: float
    total_interest: int
    timeline: list[TimelineEntry]


class AvalancheAnalysisResult(TypedDict):
    """Resultado completo del análisis avalancha."""
    minimums: SimulationResult
    snowball: SimulationResult
    avalanche: SimulationResult
    savings_vs_min: int
    months_saved: int
    savings_vs_snow: int
    order: list[DebtDict]
    extra_monthly: int


class NextActionResult(TypedDict, total=False):
    """Resultado de la próxima acción avalancha."""
    name: str
    extra_payment: int
    ea: float
    balance: int
    monthly_min: int
    total_this_month: int


def _get_ea(debt: DebtDict) -> float:
    """Obtiene la tasa EA de un diccionario de deuda."""
    return debt.get("interest_rate_ea", debt.get("ea", 0.0))


def _priority_avalanche(debt: DebtDict) -> float:
    """Clave de prioridad para avalancha: mayor EA primero."""
    return -_get_ea(debt)


def _priority_snowball(debt: DebtDict) -> float:
    """Clave de prioridad para bola de nieve: menor saldo primero."""
    return debt["current_balance"]


def _priority_minimums(debt: DebtDict) -> float:
    """Clave de prioridad para mínimos: mayor EA primero (igual que avalancha)."""
    return -_get_ea(debt)


def _normalize_debts(debts: list[DebtDict]) -> list[DebtDict]:
    """Normaliza las claves de los diccionarios de deuda."""
    state = copy.deepcopy(debts)
    for i, d in enumerate(state):
        if "interest_rate_mv" not in d and "ea" in d:
            d["interest_rate_mv"] = ea_to_mv(d["ea"])
        if "monthly_payment" not in d and "monthly" in d:
            d["monthly_payment"] = d["monthly"]
        if "current_balance" not in d and "balance" in d:
            d["current_balance"] = d["balance"]
        if "name" not in d:
            d["name"] = f"deuda_{i}"
    return state


def _select_priority_key(
    strategy: Literal["minimums", "snowball", "avalanche"]
) -> Callable[[DebtDict], float]:
    """Selecciona la función de prioridad según la estrategia."""
    if strategy == "avalanche":
        return _priority_avalanche
    if strategy == "snowball":
        return _priority_snowball
    return _priority_minimums


def _apply_minimums(state: list[DebtDict]) -> int:
    """Aplica pagos mínimos a todas las deudas. Retorna interés del mes en COP."""
    month_interest = Decimal("0")
    for d in state:
        if d["current_balance"] <= 0:
            continue
        # Convertir a Decimal para cálculo preciso
        balance = Decimal(str(d["current_balance"]))
        mv = Decimal(str(d["interest_rate_mv"]))
        monthly_payment = Decimal(str(d["monthly_payment"]))

        interest = (balance * mv).quantize(Decimal("1"), rounding=ROUND_HALF_EVEN)
        min_payment = min(monthly_payment, balance + interest)
        capital = min_payment - interest
        new_balance = max(balance - capital, Decimal("0"))

        d["current_balance"] = int(new_balance)
        month_interest += interest
    return int(month_interest.quantize(Decimal("1"), rounding=ROUND_HALF_EVEN))


def _apply_extra(
    state: list[DebtDict], extra: int, priority_key: Callable[[DebtDict], float]
) -> int:
    """Aplica pago extra a la deuda prioritaria. Retorna extra restante."""
    remaining_extra = Decimal(str(extra))
    active = sorted([d for d in state if d["current_balance"] > 0], key=priority_key)
    for d in active:
        if remaining_extra <= 0:
            break
        balance = Decimal(str(d["current_balance"]))
        payoff = min(remaining_extra, balance)
        d["current_balance"] = int(balance - payoff)
        remaining_extra -= payoff
    return int(remaining_extra.quantize(Decimal("1"), rounding=ROUND_HALF_EVEN))


def _record_month(
    timeline: list[TimelineEntry], month: int, month_interest: int, state: list[DebtDict]
) -> None:
    """Registra el estado del mes en el timeline."""
    timeline.append({
        "month": month,
        "interest": month_interest,
        "balances": {d["name"]: d["current_balance"] for d in state},
    })


def _simulate(
    debts: list[DebtDict],
    extra_monthly: int,
    strategy: Literal["minimums", "snowball", "avalanche"],
) -> SimulationResult:
    """
    Simula el pago de una lista de deudas con un excedente mensual.

    strategy: "avalanche" (mayor EA primero) | "snowball"
              (menor saldo primero) | "minimums" (solo mínimos)
    Retorna: meses totales, intereses totales, cronograma mes a mes.
    """
    state = _normalize_debts(debts)
    priority_key = _select_priority_key(strategy)

    total_interest = Decimal("0")
    month = 0
    timeline: list[TimelineEntry] = []

    while any(d["current_balance"] > 0 for d in state):
        month += 1
        month_interest = _apply_minimums(state)
        _apply_extra(state, extra_monthly, priority_key)

        total_interest += Decimal(str(month_interest))
        _record_month(timeline, month, month_interest, state)

        if month > 600:  # Límite de seguridad: 50 años
            break

    return {
        "months": month,
        "years": round(month / 12, 1),
        "total_interest": int(total_interest.quantize(Decimal("1"), rounding=ROUND_HALF_EVEN)),
        "timeline": timeline,
    }


def run_avalanche_analysis(
    debts: list[DebtDict], extra_monthly: int = 0
) -> AvalancheAnalysisResult:
    """
    Ejecuta tres simulaciones y devuelve la comparación completa:
    - Solo mínimos
    - Bola de nieve (menor saldo primero)
    - Avalancha (mayor EA primero)

    extra_monthly: pesos extra disponibles por mes sobre los mínimos actuales.
    """
    if not debts:
        return {}

    minimums = _simulate(debts, 0, "minimums")
    snowball = _simulate(debts, extra_monthly, "snowball")
    avalanche = _simulate(debts, extra_monthly, "avalanche")

    savings_vs_min = minimums["total_interest"] - avalanche["total_interest"]
    months_saved = minimums["months"] - avalanche["months"]
    savings_vs_snow = snowball["total_interest"] - avalanche["total_interest"]

    # Orden recomendado para avalancha
    order = sorted(
        [d for d in debts if d.get("current_balance", d.get("balance", 0)) > 0],
        key=lambda d: -_get_ea(d)
    )

    return AvalancheAnalysisResult(
        minimums=minimums,
        snowball=snowball,
        avalanche=avalanche,
        savings_vs_min=savings_vs_min,
        months_saved=months_saved,
        savings_vs_snow=savings_vs_snow,
        order=order,
        extra_monthly=extra_monthly,
    )


def get_next_avalanche_action(debts: list[DebtDict], extra_monthly: int) -> NextActionResult:
    """
    Devuelve la acción concreta para este mes:
    qué deuda recibe el abono extra y cuánto.
    """
    active = sorted(
        [d for d in debts if d.get("current_balance", d.get("balance", 0)) > 0],
        key=lambda d: -_get_ea(d)
    )
    if not active:
        return {}
    target = active[0]
    return {
        "name": target["name"],
        "extra_payment": extra_monthly,
        "ea": _get_ea(target),
        "balance": target.get("current_balance", target.get("balance", 0)),
        "monthly_min": target.get("monthly_payment", target.get("monthly", 0)),
        "total_this_month": target.get("monthly_payment", target.get("monthly", 0)) + extra_monthly,
    }
