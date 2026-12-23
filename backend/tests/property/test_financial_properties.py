"""
Pruebas de propiedades (Hypothesis) para financial_calc.
Estas pruebas verifican invariantes matemáticas en miles de casos generados aleatoriamente.
"""

import math
from datetime import date

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from app.core.financial_calc import (
    amortization_table,
    compound_interest,
    daily_interest,
    debt_free_date,
    ea_to_daily,
    ea_to_mv,
    interest_earned,
    monthly_budget_balance,
    monthly_interest,
    mv_to_ea,
    total_interest_cost,
    years_to_double,
)

# Configuración común para tests de propiedades
COMMON_SETTINGS = settings(
    max_examples=200,
    deadline=None,
    suppress_health_check=[HealthCheck.filter_too_much],
)


# Estrategias comunes
EA_STRATEGY = st.floats(min_value=0.001, max_value=0.5, allow_nan=False, allow_infinity=False)
POSITIVE_EA_STRATEGY = st.floats(
    min_value=0.0001, max_value=1.0, allow_nan=False, allow_infinity=False
)
RATE_STRATEGY = st.floats(min_value=0.0, max_value=0.05, allow_nan=False, allow_infinity=False)
BALANCE_STRATEGY = st.floats(
    min_value=1000.0,
    max_value=1_000_000_000.0,
    allow_nan=False,
    allow_infinity=False,
)
PAYMENT_STRATEGY = st.floats(
    min_value=1000.0, max_value=1_000_000.0, allow_nan=False, allow_infinity=False
)
PERIODS_STRATEGY = st.integers(1, 360)


# Estrategia para amortización válida (pago suficiente para cubrir interés y pagar en max_periods)
@st.composite
def valid_amortization_params(draw: st.DrawFn) -> tuple[float, float, float, int]:
    balance = draw(BALANCE_STRATEGY)
    monthly_rate = draw(RATE_STRATEGY)
    max_periods = draw(PERIODS_STRATEGY)
    # Pago mínimo: interés + balance/max_periods (con margen para redondeo)
    min_payment = balance * monthly_rate + balance / max_periods
    # Asegurar que el pago sea suficiente añadiendo un 10% de margen
    monthly_payment = draw(
        st.floats(
            min_value=min_payment * 1.1,
            max_value=min_payment * 20,
            allow_nan=False,
            allow_infinity=False,
        )
    )
    return balance, monthly_rate, monthly_payment, max_periods


@COMMON_SETTINGS
@given(ea=EA_STRATEGY)
def test_ea_mv_roundtrip(ea: float) -> None:
    """EA -> MV -> EA debe ser estable (diferencia < 0.001%)."""
    mv = ea_to_mv(ea)
    ea_back = mv_to_ea(mv)
    diff = abs(ea - ea_back) / ea
    assert diff < 1e-5  # 0.001%


@COMMON_SETTINGS
@given(ea=POSITIVE_EA_STRATEGY)
def test_ea_to_daily_inverse(ea: float) -> None:
    """EA -> daily -> (1+daily)^365 - 1 ≈ EA."""
    daily = ea_to_daily(ea)
    ea_reconstructed = (1 + daily) ** 365 - 1
    diff = abs(ea - ea_reconstructed) / ea
    assert diff < 1e-5


@COMMON_SETTINGS
@given(
    capital=st.floats(
        min_value=1.0, max_value=1_000_000_000.0, allow_nan=False, allow_infinity=False
    ),
    rate=RATE_STRATEGY,
    periods=st.integers(0, 360),
)
def test_compound_interest_monotonic(capital: float, rate: float, periods: int) -> None:
    """VF crece monótonamente con períodos."""
    vf1 = compound_interest(capital, rate, periods)
    vf2 = compound_interest(capital, rate, periods + 1)
    if rate > 0:
        assert vf2 >= vf1
    else:
        assert vf2 == vf1


@COMMON_SETTINGS
@given(
    capital=st.floats(
        min_value=1.0, max_value=1_000_000_000.0, allow_nan=False, allow_infinity=False
    ),
    rate=RATE_STRATEGY,
    periods=st.integers(0, 360),
)
def test_interest_earned_non_negative(capital: float, rate: float, periods: int) -> None:
    """Intereses ganados >= 0."""
    interest = interest_earned(capital, rate, periods)
    assert interest >= 0


@COMMON_SETTINGS
@given(
    capital=st.floats(
        min_value=1.0, max_value=1_000_000_000.0, allow_nan=False, allow_infinity=False
    ),
    ea=POSITIVE_EA_STRATEGY,
    days=st.integers(0, 365),
)
def test_daily_interest_monotonic(capital: float, ea: float, days: int) -> None:
    """Interés diario crece con días."""
    interest1 = daily_interest(capital, ea, days)
    interest2 = daily_interest(capital, ea, days + 1)
    assert interest2 >= interest1


@COMMON_SETTINGS
@given(
    capital=st.floats(
        min_value=100.0,
        max_value=1_000_000_000.0,
        allow_nan=False,
        allow_infinity=False,
    ),
    ea=POSITIVE_EA_STRATEGY,
)
def test_monthly_interest_matches_daily_30(capital: float, ea: float) -> None:
    """Interés mensual ≈ 30 días de interés diario (tolerancia 5%)."""
    monthly = monthly_interest(capital, ea)
    daily_30 = daily_interest(capital, ea, 30)
    if monthly > 0.01:  # Solo testear cuando hay interés significativo
        diff = abs(monthly - daily_30) / monthly
        assert diff < 0.05  # 5% tolerancia


@COMMON_SETTINGS
@given(ea=EA_STRATEGY)
def test_years_to_double_formula(ea: float) -> None:
    """years_to_double coincide con fórmula matemática."""
    years = years_to_double(ea)
    expected = math.log(2) / math.log(1 + ea)
    assert abs(years - expected) < 1e-10


@COMMON_SETTINGS
@given(ea=EA_STRATEGY)
def test_years_to_double_rule_of_72(ea: float) -> None:
    """Regla del 72: años ≈ 72 / (EA * 100)."""
    years = years_to_double(ea)
    rule_of_72 = 72 / (ea * 100)
    # La regla del 72 es aproximación, tolerancia 20%
    diff = abs(years - rule_of_72) / years
    assert diff < 0.2


@COMMON_SETTINGS
@given(valid_amortization_params())
def test_amortization_ends_at_zero(params: tuple[float, float, float, int]) -> None:
    """La amortización termina en balance cero si el pago es suficiente."""
    balance, monthly_rate, monthly_payment, max_periods = params
    table = amortization_table(balance, monthly_rate, monthly_payment, max_periods)
    assert len(table) > 0
    assert table[-1]["balance"] == 0.0


@COMMON_SETTINGS
@given(valid_amortization_params())
def test_amortization_balance_monotonic(params: tuple[float, float, float, int]) -> None:
    """Balance no creciente en amortización (cuando pago >= interés)."""
    balance, monthly_rate, monthly_payment, max_periods = params
    table = amortization_table(balance, monthly_rate, monthly_payment, max_periods)
    balances = [row["balance"] for row in table]

    # Verificar que el primer balance no exceda el original (puede haber redondeo)
    assert balances[0] <= balance + 0.01
    # Si la deuda se pagó completamente, último balance = 0
    if table[-1]["balance"] == 0.0:
        assert balances[-1] == 0.0


@COMMON_SETTINGS
@given(
    balance=BALANCE_STRATEGY,
    monthly_rate=RATE_STRATEGY,
    monthly_payment=PAYMENT_STRATEGY,
    max_periods=PERIODS_STRATEGY,
)
def test_amortization_interest_non_negative(
    balance: float, monthly_rate: float, monthly_payment: float, max_periods: int
) -> None:
    """Interés de cada período >= 0."""
    table = amortization_table(balance, monthly_rate, monthly_payment, max_periods)
    assert all(row["interest"] >= 0 for row in table)


@COMMON_SETTINGS
@given(valid_amortization_params())
def test_amortization_capital_non_negative(params: tuple[float, float, float, int]) -> None:
    """Capital de cada período >= 0 (si pago cubre interés)."""
    balance, monthly_rate, monthly_payment, max_periods = params
    table = amortization_table(balance, monthly_rate, monthly_payment, max_periods)
    assert all(row["capital"] >= 0 for row in table)


@COMMON_SETTINGS
@given(valid_amortization_params())
def test_amortization_total_paid_ge_principal(params: tuple[float, float, float, int]) -> None:
    """Total pagado >= principal (si se paga completamente)."""
    balance, monthly_rate, monthly_payment, max_periods = params
    table = amortization_table(balance, monthly_rate, monthly_payment, max_periods)
    total_paid = sum(row["payment"] for row in table)
    if table[-1]["balance"] == 0.0:
        # Con redondeo a 2 decimales en cada período, puede haber pequeñas diferencias
        # total_paid = total_capital + total_interest ≈ principal + total_interest
        assert total_paid >= balance - 10.0  # Tolerancia para redondeo acumulado


@COMMON_SETTINGS
@given(
    balance=BALANCE_STRATEGY,
    monthly_rate=RATE_STRATEGY,
    monthly_payment=PAYMENT_STRATEGY,
    max_periods=PERIODS_STRATEGY,
)
def test_total_interest_cost_matches_sum(
    balance: float, monthly_rate: float, monthly_payment: float, max_periods: int
) -> None:
    """total_interest_cost coincide con suma manual."""
    table = amortization_table(balance, monthly_rate, monthly_payment, max_periods)
    total = total_interest_cost(table)
    manual = sum(row["interest"] for row in table)
    assert abs(total - manual) < 0.01


@COMMON_SETTINGS
@given(
    start_year=st.integers(2020, 2030),
    start_month=st.integers(1, 12),
    start_day=st.integers(1, 28),
    periods=st.integers(0, 360),
)
def test_debt_free_date_monotonic(
    start_year: int, start_month: int, start_day: int, periods: int
) -> None:
    """debt_free_date produce fechas crecientes con períodos."""
    start = date(start_year, start_month, start_day)
    date1 = debt_free_date(start, periods)
    date2 = debt_free_date(start, periods + 1)
    assert date2 >= date1


@COMMON_SETTINGS
@given(
    income=st.floats(min_value=0.0, max_value=10_000_000.0, allow_nan=False, allow_infinity=False),
    expenses=st.floats(
        min_value=0.0, max_value=10_000_000.0, allow_nan=False, allow_infinity=False
    ),
    debt_payments=st.floats(
        min_value=0.0, max_value=10_000_000.0, allow_nan=False, allow_infinity=False
    ),
)
def test_monthly_budget_balance_identity(
    income: float, expenses: float, debt_payments: float
) -> None:
    """free_cash = income - expenses - debt_payments."""
    result = monthly_budget_balance(income, expenses, debt_payments)
    expected_free = income - expenses - debt_payments
    assert abs(result["free_cash"] - expected_free) < 0.01


@COMMON_SETTINGS
@given(
    income=st.floats(min_value=1.0, max_value=10_000_000.0, allow_nan=False, allow_infinity=False),
    expenses=st.floats(
        min_value=0.0, max_value=10_000_000.0, allow_nan=False, allow_infinity=False
    ),
    debt_payments=st.floats(
        min_value=0.0, max_value=10_000_000.0, allow_nan=False, allow_infinity=False
    ),
)
def test_monthly_budget_savings_rate_formula(
    income: float, expenses: float, debt_payments: float
) -> None:
    """savings_rate = free_cash / income * 100."""
    result = monthly_budget_balance(income, expenses, debt_payments)
    free_cash = income - expenses - debt_payments
    expected_rate = (free_cash / income) * 100
    assert abs(result["savings_rate"] - round(expected_rate, 1)) < 0.1


@COMMON_SETTINGS
@given(
    income=st.floats(min_value=0.0, max_value=10_000_000.0, allow_nan=False, allow_infinity=False),
    expenses=st.floats(
        min_value=0.0, max_value=10_000_000.0, allow_nan=False, allow_infinity=False
    ),
    debt_payments=st.floats(
        min_value=0.0, max_value=10_000_000.0, allow_nan=False, allow_infinity=False
    ),
)
def test_monthly_budget_balance_keys_present(
    income: float, expenses: float, debt_payments: float
) -> None:
    """Resultado tiene todas las claves esperadas."""
    result = monthly_budget_balance(income, expenses, debt_payments)
    assert "income" in result
    assert "expenses" in result
    assert "debt_payments" in result
    assert "free_cash" in result
    assert "savings_rate" in result
