"""
Modelo de costos Davibank con parámetros editables desde la tabla annual_constants.

Cálculo simple: cuota_manejo + seguro + (balance * tasa_mv)
"""

from decimal import ROUND_HALF_UP, Decimal

from app.core.colombia_payroll import Constants


def calculate_davibank_monthly_cost(balance: int, constants: Constants) -> dict[str, int]:
    """
    Calcula el costo mensual Davibank para un balance dado.

    Args:
        balance: Balance de la cuenta en COP (entero)
        constants: Constantes del año vigente con tarifas Davibank

    Returns:
        Diccionario con: cuota_manejo, seguro, interes_mv, total (todos en COP como enteros)

    Raises:
        ValueError: Si balance es negativo
    """
    if balance < 0:
        raise ValueError("Balance no puede ser negativo")

    # Cuota de manejo y seguro son fijos mensuales
    cuota_manejo = constants.davibank_fee
    seguro = constants.davibank_insurance

    # Interés MV = balance * tasa_mv (redondeado al entero más cercano con ROUND_HALF_UP)
    interes_mv = int(
        (Decimal(balance) * constants.davibank_mv_rate).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )

    total = cuota_manejo + seguro + interes_mv

    return {
        "cuota_manejo": cuota_manejo,
        "seguro": seguro,
        "interes_mv": interes_mv,
        "total": total,
    }
