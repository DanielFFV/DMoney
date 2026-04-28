"""
Calculadoras financieras puras — sin estado, sin efectos secundarios.
Soporta conversión de tasas EA ↔ MV ↔ Diaria, interés compuesto,
tablas de amortización y proyección de inversiones.
"""


def ea_to_mv(ea: float) -> float:
    """Tasa Efectiva Anual → Tasa Mensual Vencida."""
    return (1 + ea) ** (1 / 12) - 1


def ea_to_daily(ea: float) -> float:
    """Tasa Efectiva Anual → Tasa Diaria."""
    return (1 + ea) ** (1 / 365) - 1


def mv_to_ea(mv: float) -> float:
    """Tasa Mensual Vencida → Tasa Efectiva Anual."""
    return (1 + mv) ** 12 - 1


def compound_interest(capital: float, rate: float, periods: int) -> float:
    """Interés compuesto: VF = capital * (1 + tasa)^periodos."""
    return capital * (1 + rate) ** periods


def interest_earned(capital: float, rate: float, periods: int) -> float:
    """Intereses ganados = VF - capital."""
    return compound_interest(capital, rate, periods) - capital


def daily_interest(capital: float, ea: float, days: int) -> float:
    """Rendimiento de una inversión en N días dada la tasa EA."""
    daily = ea_to_daily(ea)
    return interest_earned(capital, daily, days)


def monthly_interest(capital: float, ea: float) -> float:
    """Interés de un mes completo dada la tasa EA."""
    mv = ea_to_mv(ea)
    return capital * mv


def years_to_double(ea: float) -> float:
    """Años para duplicar capital a una tasa EA (regla del 72 exacta)."""
    if ea <= 0:
        return float("inf")
    import math
    return math.log(2) / math.log(1 + ea)


def amortization_table(
    balance: float,
    monthly_rate: float,
    monthly_payment: float,
    max_periods: int = 360,
) -> list[dict]:
    """
    Genera la tabla de amortización para un crédito.
    Retorna lista de dicts con: period, payment, interest, capital, balance.
    """
    rows = []
    for period in range(1, max_periods + 1):
        if balance <= 0:
            break
        interest = balance * monthly_rate
        capital = monthly_payment - interest
        if capital > balance:
            capital = balance
            payment = balance + interest
        else:
            payment = monthly_payment
        balance -= capital
        rows.append({
            "period": period,
            "payment": round(payment, 2),
            "interest": round(interest, 2),
            "capital": round(capital, 2),
            "balance": round(max(balance, 0), 2),
        })
    return rows


def total_interest_cost(amortization: list[dict]) -> float:
    """Suma total de intereses pagados en toda la vida del crédito."""
    return sum(row["interest"] for row in amortization)


def debt_free_date(start_date, periods: int):
    """Fecha estimada de pago total de la deuda."""
    from dateutil.relativedelta import relativedelta
    return start_date + relativedelta(months=periods)


def monthly_budget_balance(income: float, expenses: float, debt_payments: float) -> dict:
    """Resumen del balance mensual."""
    free_cash = income - expenses - debt_payments
    savings_rate = (free_cash / income * 100) if income > 0 else 0
    return {
        "income": income,
        "expenses": expenses,
        "debt_payments": debt_payments,
        "free_cash": free_cash,
        "savings_rate": round(savings_rate, 1),
    }
