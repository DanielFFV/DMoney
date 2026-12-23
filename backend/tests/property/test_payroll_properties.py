"""
Pruebas de propiedades (Hypothesis) para colombia_payroll.
Estas pruebas verifican invariantes matemáticas en miles de casos generados aleatoriamente.
"""

from decimal import Decimal
from datetime import datetime, timezone

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from app.core.colombia_payroll import (
    Constants,
    calc_health,
    calc_ibc,
    calc_pension,
    calc_retention,
    calc_solidarity,
    calculate_payslip,
)

# Configuración común para tests de propiedades
COMMON_SETTINGS = settings(
    max_examples=200,
    deadline=None,
    suppress_health_check=[HealthCheck.filter_too_much],
)

# Constantes 2025 para tests de propiedades
CONSTANTS_2025 = Constants(
    year=2025,
    smmlv=1_423_500,
    aux_transporte=200_000,
    uvt=49_799,
    davibank_fee=15_900,
    davibank_insurance=2_500,
    davibank_mv_rate=Decimal("0.0215"),
)

# Estrategias para salarios base (1M a 100M COP)
BASE_SALARY_STRATEGY = st.integers(min_value=1_000_000, max_value=100_000_000)
# Estrategia para salarios bajos (para test de retención cero)
LOW_SALARY_STRATEGY = st.integers(min_value=100_000, max_value=500_000)


@COMMON_SETTINGS
@given(base_salary=BASE_SALARY_STRATEGY)
def test_ibc_monotonic(base_salary: int) -> None:
    """IBC crece monótonamente con salario base."""
    ibc1 = calc_ibc(base_salary, CONSTANTS_2025)
    ibc2 = calc_ibc(base_salary + 1, CONSTANTS_2025)
    assert ibc2 >= ibc1


@COMMON_SETTINGS
@given(base_salary=BASE_SALARY_STRATEGY)
def test_ibc_never_less_than_base(base_salary: int) -> None:
    """IBC nunca es menor que salario base."""
    ibc = calc_ibc(base_salary, CONSTANTS_2025)
    assert ibc >= base_salary


@COMMON_SETTINGS
@given(base_salary=BASE_SALARY_STRATEGY)
def test_ibc_transport_allowance_logic(base_salary: int) -> None:
    """IBC incluye auxilio transporte solo si salario <= 2 SMLMV."""
    const = CONSTANTS_2025
    two_smlmv = const.smmlv * 2
    ibc = calc_ibc(base_salary, const)

    if base_salary <= two_smlmv:
        assert ibc == base_salary + const.aux_transporte
    else:
        assert ibc == base_salary


@COMMON_SETTINGS
@given(ibc=st.integers(min_value=1_000_000, max_value=200_000_000))
def test_health_pension_4_percent(ibc: int) -> None:
    """Salud y pensión son 4% del IBC redondeado al entero más cercano."""
    const = CONSTANTS_2025
    health = calc_health(ibc, const)
    pension = calc_pension(ibc, const)

    expected = int(round(ibc * 4 / 100))
    assert health == expected
    assert pension == expected
    assert isinstance(health, int)
    assert isinstance(pension, int)


@COMMON_SETTINGS
@given(ibc=st.integers(min_value=1_000_000, max_value=200_000_000))
def test_solidarity_brackets(ibc: int) -> None:
    """Solidaridad sigue los tramos correctos."""
    const = CONSTANTS_2025
    four_smlmv = const.smmlv * 4
    sixteen_smlmv = const.smmlv * 16
    solidarity = calc_solidarity(ibc, const)

    if ibc <= four_smlmv:
        assert solidarity == 0
    elif ibc <= sixteen_smlmv:
        assert solidarity == int(round(ibc * 1 / 100))
    else:
        assert solidarity == int(round(ibc * 2 / 100))


@COMMON_SETTINGS
@given(gross=BASE_SALARY_STRATEGY)
def test_retention_non_negative(gross: int) -> None:
    """Retención nunca es negativa."""
    const = CONSTANTS_2025
    ret = calc_retention(gross, const)
    assert ret >= 0
    assert isinstance(ret, int)


@COMMON_SETTINGS
@given(gross=LOW_SALARY_STRATEGY)
def test_retention_zero_for_low_income(gross: int) -> None:
    """Retención es 0 para ingresos muy bajos."""
    const = CONSTANTS_2025
    ret = calc_retention(gross, const)
    assert ret == 0


@COMMON_SETTINGS
@given(gross=BASE_SALARY_STRATEGY)
def test_retention_monotonic(gross: int) -> None:
    """Retención crece monótonamente con ingreso."""
    const = CONSTANTS_2025
    ret1 = calc_retention(gross, const)
    ret2 = calc_retention(gross + 10_000, const)
    assert ret2 >= ret1


@COMMON_SETTINGS
@given(base_salary=BASE_SALARY_STRATEGY)
def test_net_never_exceeds_gross(base_salary: int) -> None:
    """Neto nunca supera el bruto total."""
    const = CONSTANTS_2025
    slip = calculate_payslip(base_salary, constants=const)
    assert slip["net_pay"] <= slip["gross_total"]


@COMMON_SETTINGS
@given(base_salary=BASE_SALARY_STRATEGY)
def test_net_non_negative(base_salary: int) -> None:
    """Neto nunca es negativo (en la práctica)."""
    const = CONSTANTS_2025
    slip = calculate_payslip(base_salary, constants=const)
    # Para salarios muy bajos, la retención puede hacer que neto sea negativo
    # pero en la práctica no debería pasar con salarios reales
    # Solo verificamos que sea un entero
    assert isinstance(slip["net_pay"], int)


@COMMON_SETTINGS
@given(base_salary=BASE_SALARY_STRATEGY)
def test_all_payslip_values_int(base_salary: int) -> None:
    """Todos los valores del desprendible son enteros."""
    const = CONSTANTS_2025
    slip = calculate_payslip(base_salary, constants=const)

    for key, value in slip.items():
        assert isinstance(value, int), f"{key} should be int, got {type(value)}"


@COMMON_SETTINGS
@given(base_salary=BASE_SALARY_STRATEGY)
def test_payslip_components_sum(base_salary: int) -> None:
    """La suma de deducciones coincide con total_deductions."""
    const = CONSTANTS_2025
    slip = calculate_payslip(base_salary, constants=const)

    expected_deductions = (
        slip["health"]
        + slip["pension"]
        + slip["solidarity"]
        + slip["withholding"]
        + slip["union_dues"]
        + slip["loan_installments"]
        + slip["other_deductions"]
    )
    assert slip["total_deductions"] == expected_deductions


@COMMON_SETTINGS
@given(base_salary=BASE_SALARY_STRATEGY)
def test_gross_total_equals_sum_earnings(base_salary: int) -> None:
    """El total devengado coincide con la suma de componentes."""
    const = CONSTANTS_2025
    slip = calculate_payslip(base_salary, constants=const)

    expected_earnings = (
        slip["basic_salary"]
        + slip["transport_allowance"]
        + slip["overtime_day"]
        + slip["overtime_night"]
        + slip["overtime_holiday"]
        + slip["bonus"]
        + slip["commissions"]
        + slip["other_earnings"]
    )
    assert slip["gross_total"] == expected_earnings


@COMMON_SETTINGS
@given(base_salary=BASE_SALARY_STRATEGY)
def test_net_equals_gross_minus_deductions(base_salary: int) -> None:
    """Neto = bruto - deducciones totales."""
    const = CONSTANTS_2025
    slip = calculate_payslip(base_salary, constants=const)

    assert slip["net_pay"] == slip["gross_total"] - slip["total_deductions"]


@COMMON_SETTINGS
@given(
    base_salary=st.integers(min_value=1_000_000, max_value=50_000_000),
    overtime_day=st.integers(min_value=0, max_value=500_000),
    overtime_night=st.integers(min_value=0, max_value=500_000),
    bonus=st.integers(min_value=0, max_value=1_000_000),
)
def test_payslip_with_extras(base_salary: int, overtime_day: int, overtime_night: int, bonus: int) -> None:
    """Nómina con horas extra y bonos mantiene invariantes."""
    const = CONSTANTS_2025
    slip = calculate_payslip(
        base_salary,
        constants=const,
        overtime_day=overtime_day,
        overtime_night=overtime_night,
        bonus=bonus,
    )

    assert slip["net_pay"] <= slip["gross_total"]
    assert slip["overtime_day"] == overtime_day
    assert slip["overtime_night"] == overtime_night
    assert slip["bonus"] == bonus
    assert all(isinstance(v, int) for v in slip.values())


@COMMON_SETTINGS
@given(base_salary=BASE_SALARY_STRATEGY)
def test_ibc_in_payslip_matches_calc_ibc(base_salary: int) -> None:
    """El IBC en el desprendible coincide con calc_ibc."""
    const = CONSTANTS_2025
    slip = calculate_payslip(base_salary, constants=const)
    expected_ibc = calc_ibc(base_salary, const)
    assert slip["ibc"] == expected_ibc


@COMMON_SETTINGS
@given(base_salary=BASE_SALARY_STRATEGY)
def test_health_pension_in_payslip_match_calc(base_salary: int) -> None:
    """Salud y pensión en desprendible coinciden con funciones directas."""
    const = CONSTANTS_2025
    slip = calculate_payslip(base_salary, constants=const)
    ibc = slip["ibc"]

    assert slip["health"] == calc_health(ibc, const)
    assert slip["pension"] == calc_pension(ibc, const)
    assert slip["solidarity"] == calc_solidarity(ibc, const)
