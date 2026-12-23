"""
Pruebas de propiedades (Hypothesis) para financial_calc.
Estas pruebas verifican invariantes matemáticas en miles de casos generados aleatoriamente.
"""

from decimal import Decimal

from hypothesis import given, settings
from hypothesis import strategies as st

from app.core.financial_calc import (
    ea_to_mv,
    mv_to_ea,
    tabla_amortizacion,
)


@settings(max_examples=200, deadline=None)
@given(
    ea=st.decimals(min_value='0', max_value='1', places=6),
    n=st.integers(1, 360)
)
def test_ea_mv_roundtrip_stability(ea: Decimal, n: int):
    """EA → MV → EA debe ser estable (diferencia < 0.0001%)."""
    mv = ea_to_mv(ea)
    ea_back = mv_to_ea(mv)
    if ea > 0:
        diff = abs(ea - ea_back) / ea
        assert diff < Decimal('0.000001')
    else:
        assert ea_back == Decimal('0')


@settings(max_examples=100)
@given(
    principal=st.integers(1000, 1_000_000_000),
    mv=st.decimals(min_value='0', max_value='0.05', places=6),
    n=st.integers(1, 360)
)
def test_amortization_ends_at_zero(principal: int, mv: Decimal, n: int):
    """La amortización siempre termina en saldo cero."""
    tabla = tabla_amortizacion(principal, mv, n)
    assert tabla[-1]["saldo"] == 0


@settings(max_examples=100)
@given(
    principal=st.integers(1000, 1_000_000_000),
    mv=st.decimals(min_value='0', max_value='0.05', places=6),
    n=st.integers(1, 360)
)
def test_total_capital_equals_principal(principal: int, mv: Decimal, n: int):
    """Suma de capital = principal original."""
    tabla = tabla_amortizacion(principal, mv, n)
    assert sum(row["capital"] for row in tabla) == principal


@settings(max_examples=100)
@given(
    principal=st.integers(1000, 1_000_000_000),
    mv=st.decimals(min_value='0.000001', max_value='0.05', places=6),  # Exclude mv=0
    n=st.integers(1, 360)
)
def test_installment_constant(principal: int, mv: Decimal, n: int):
    """Cuota fija en todas las filas (francés)."""
    tabla = tabla_amortizacion(principal, mv, n)
    assert all(row["cuota"] == tabla[0]["cuota"] for row in tabla)


@settings(max_examples=100)
@given(
    principal=st.integers(1000, 1_000_000_000),
    mv=st.decimals(min_value='0', max_value='0.05', places=6),
    n=st.integers(1, 360)
)
def test_net_never_exceeds_gross(principal: int, mv: Decimal, n: int):
    """Total pagado ≥ principal (interés ≥ 0)."""
    tabla = tabla_amortizacion(principal, mv, n)
    total = sum(row["cuota"] for row in tabla)
    assert total >= principal


@settings(max_examples=100)
@given(
    principal=st.integers(1000, 1_000_000_000),
    mv=st.decimals(min_value='0', max_value='0.05', places=6),
    n=st.integers(1, 360)
)
def test_interest_non_negative(principal: int, mv: Decimal, n: int):
    """Interés de cada cuota ≥ 0."""
    tabla = tabla_amortizacion(principal, mv, n)
    assert all(row["interes"] >= 0 for row in tabla)


@settings(max_examples=100)
@given(
    principal=st.integers(1000, 1_000_000_000),
    mv=st.decimals(min_value='0', max_value='0.05', places=6),
    n=st.integers(1, 360)
)
def test_capital_non_negative(principal: int, mv: Decimal, n: int):
    """Capital de cada cuota ≥ 0."""
    tabla = tabla_amortizacion(principal, mv, n)
    assert all(row["capital"] >= 0 for row in tabla)


@settings(max_examples=100)
@given(
    principal=st.integers(1000, 1_000_000_000),
    mv=st.decimals(min_value='0', max_value='0.05', places=6),
    n=st.integers(1, 360)
)
def test_saldo_decreasing(principal: int, mv: Decimal, n: int):
    """Saldo no creciente monótonamente."""
    tabla = tabla_amortizacion(principal, mv, n)
    saldos = [row["saldo"] for row in tabla]
    assert all(saldos[i] >= saldos[i+1] for i in range(len(saldos)-1))
    assert saldos[0] <= principal  # Primera cuota no aumenta saldo
    assert saldos[-1] == 0  # Último saldo = 0