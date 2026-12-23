"""
Cálculos financieros puros para FinControl.

Reglas:
- Dinero siempre como enteros COP o Decimal.
- Nunca float en cálculos internos.
- Redondeo bancario (ROUND_HALF_EVEN).
- Funciones puras, sin efectos secundarios.
- Interfaz pública usa float en la frontera de la API.
"""

from datetime import date, timedelta
from decimal import ROUND_HALF_EVEN, Decimal, getcontext

# Precisión suficiente para cálculos financieros
getcontext().prec = 28


def _to_decimal(value: float) -> Decimal:
    """Convierte float a Decimal de forma segura."""
    return Decimal(str(value))


def _to_float(value: Decimal) -> float:
    """Convierte Decimal a float."""
    return float(value)


def ea_to_mv(ea: float) -> float:
    """
    Convierte Tasa Efectiva Anual (EA) a Mensual Vencida (MV).

    Fórmula: MV = (1 + EA)^(1/12) - 1
    """
    ea_decimal = _to_decimal(ea)
    if ea_decimal < 0:
        raise ValueError("EA no puede ser negativa")
    mv = (Decimal(1) + ea_decimal) ** (Decimal(1) / Decimal(12)) - Decimal(1)
    return _to_float(mv)


def ea_to_daily(ea: float) -> float:
    """
    Convierte Tasa Efectiva Anual (EA) a tasa diaria.

    Fórmula: Diaria = (1 + EA)^(1/365) - 1
    """
    ea_decimal = _to_decimal(ea)
    if ea_decimal < 0:
        raise ValueError("EA no puede ser negativa")
    daily = (Decimal(1) + ea_decimal) ** (Decimal(1) / Decimal(365)) - Decimal(1)
    return _to_float(daily)


def mv_to_ea(mv: float) -> float:
    """
    Convierte Tasa Mensual Vencida (MV) a Efectiva Anual (EA).

    Fórmula: EA = (1 + MV)^12 - 1
    """
    mv_decimal = _to_decimal(mv)
    if mv_decimal < 0:
        raise ValueError("MV no puede ser negativa")
    ea = (Decimal(1) + mv_decimal) ** Decimal(12) - Decimal(1)
    return _to_float(ea)


def compound_interest(capital: float, rate: float, periods: int) -> float:
    """
    Calcula valor futuro con interés compuesto.

    Fórmula: VF = capital * (1 + rate)^periods
    """
    capital_decimal = _to_decimal(capital)
    rate_decimal = _to_decimal(rate)
    if capital_decimal < 0:
        raise ValueError("Capital no puede ser negativo")
    if rate_decimal < 0:
        raise ValueError("Tasa no puede ser negativa")
    if periods < 0:
        raise ValueError("Períodos no puede ser negativo")

    vf = capital_decimal * (Decimal(1) + rate_decimal) ** periods
    return _to_float(vf)


def interest_earned(capital: float, rate: float, periods: int) -> float:
    """
    Calcula intereses ganados = VF - capital.
    """
    vf = compound_interest(capital, rate, periods)
    return vf - capital


def daily_interest(capital: float, ea: float, days: int) -> float:
    """
    Rendimiento de una inversión en N días dada la tasa EA.
    """
    if days < 0:
        raise ValueError("Días no puede ser negativo")
    daily_rate = ea_to_daily(ea)
    return interest_earned(capital, daily_rate, days)


def monthly_interest(capital: float, ea: float) -> float:
    """
    Interés de un mes completo dada la tasa EA.
    """
    mv = ea_to_mv(ea)
    return capital * mv


def years_to_double(ea: float) -> float:
    """
    Años para duplicar capital a una tasa EA (regla del 72 exacta).

    Fórmula: ln(2) / ln(1 + EA)
    """
    import math

    if ea <= 0:
        return float("inf")
    return math.log(2) / math.log(1 + ea)


def amortization_table(
    balance: float, monthly_rate: float, monthly_payment: float, max_periods: int = 360
) -> list[dict[str, float | int]]:
    """
    Genera la tabla de amortización para un crédito.

    Retorna lista de dicts con: period, payment, interest, capital, balance.
    El último balance SIEMPRE es 0 (o muy cercano por redondeo).
    """
    balance_decimal = _to_decimal(balance)
    rate_decimal = _to_decimal(monthly_rate)
    payment_decimal = _to_decimal(monthly_payment)

    if balance_decimal <= 0:
        raise ValueError("Balance debe ser positivo")
    if rate_decimal < 0:
        raise ValueError("Tasa no puede ser negativa")
    if payment_decimal <= 0:
        raise ValueError("Pago mensual debe ser positivo")
    if max_periods <= 0:
        raise ValueError("Max períodos debe ser positivo")

    rows = []
    current_balance = balance_decimal
    fully_paid = False

    for period in range(1, max_periods + 1):
        if current_balance <= 0:
            fully_paid = True
            break

        interest = (current_balance * rate_decimal).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_EVEN
        )
        capital = payment_decimal - interest

        if capital > current_balance:
            capital = current_balance
            payment = current_balance + interest
        else:
            payment = payment_decimal

        current_balance -= capital
        # Redondear balance a 2 decimales
        current_balance = current_balance.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)

        rows.append(
            {
                "period": period,
                "payment": _to_float(payment),
                "interest": _to_float(interest),
                "capital": _to_float(capital),
                "balance": _to_float(max(current_balance, Decimal("0"))),
            }
        )

    # Asegurar que el último balance sea 0 solo si la deuda se pagó completamente
    if rows and fully_paid:
        rows[-1]["balance"] = 0.0

    return rows


def total_interest_cost(amortization: list[dict[str, float | int]]) -> float:
    """
    Suma total de intereses pagados en toda la vida del crédito.
    """
    return sum(row["interest"] for row in amortization)


def debt_free_date(start_date: date, periods: int) -> date:
    """
    Fecha estimada de pago total de la deuda.
    """
    if periods < 0:
        raise ValueError("Períodos no puede ser negativo")
    # Aproximación: 30 días por mes
    return start_date + timedelta(days=periods * 30)


def monthly_budget_balance(
    income: float, expenses: float, debt_payments: float
) -> dict[str, float]:
    """
    Resumen del balance mensual.
    """
    if income < 0:
        raise ValueError("Ingresos no pueden ser negativos")
    if expenses < 0:
        raise ValueError("Gastos no pueden ser negativos")
    if debt_payments < 0:
        raise ValueError("Pagos de deuda no pueden ser negativos")

    free_cash = income - expenses - debt_payments
    savings_rate = (free_cash / income * 100) if income > 0 else 0

    return {
        "income": income,
        "expenses": expenses,
        "debt_payments": debt_payments,
        "free_cash": free_cash,
        "savings_rate": round(savings_rate, 1),
    }
