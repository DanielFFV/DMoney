"""
Tests unitarios para financial_calc.py - funciones públicas con interfaz float.
"""

from datetime import date

import pytest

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


class TestTasaConversiones:
    """Tests de conversión de tasas."""

    def test_ea_to_mv_basic(self) -> None:
        """EA 25.69% -> MV ~1.932%"""
        mv = ea_to_mv(0.2569)
        assert abs(mv - 0.01932) < 0.0001

    def test_ea_to_mv_zero(self) -> None:
        """EA 0% -> MV 0%"""
        assert ea_to_mv(0.0) == 0.0

    def test_ea_to_mv_negative_raises(self) -> None:
        """EA negativa debe lanzar error."""
        with pytest.raises(ValueError):
            ea_to_mv(-0.01)

    def test_mv_to_ea_basic(self) -> None:
        """MV 1.932% -> EA ~25.81%"""
        ea = mv_to_ea(0.01932)
        assert abs(ea - 0.2581) < 0.001

    def test_mv_to_ea_zero(self) -> None:
        """MV 0% -> EA 0%"""
        assert mv_to_ea(0.0) == 0.0

    def test_mv_to_ea_negative_raises(self) -> None:
        """MV negativa debe lanzar error."""
        with pytest.raises(ValueError):
            mv_to_ea(-0.01)

    def test_ea_mv_roundtrip(self) -> None:
        """EA -> MV -> EA debe ser estable."""
        ea_original = 0.2569
        mv = ea_to_mv(ea_original)
        ea_back = mv_to_ea(mv)
        diff = abs(ea_original - ea_back) / ea_original
        assert diff < 0.0001  # < 0.01%

    def test_ea_to_daily(self) -> None:
        """EA a tasa diaria."""
        daily = ea_to_daily(0.24)
        assert daily > 0
        assert daily < 0.001


class TestInteresCompuesto:
    """Tests de interés compuesto."""

    def test_compound_interest_basic(self) -> None:
        """VF = capital * (1 + rate)^periods"""
        vf = compound_interest(1000.0, 0.05, 10)
        # 1000 * 1.05^10 = 1628.89
        assert abs(vf - 1628.89) < 1.0

    def test_compound_interest_zero_rate(self) -> None:
        """Tasa 0% -> VF = capital"""
        vf = compound_interest(1000.0, 0.0, 10)
        assert vf == 1000.0

    def test_compound_interest_zero_periods(self) -> None:
        """0 períodos -> VF = capital"""
        vf = compound_interest(1000.0, 0.05, 0)
        assert vf == 1000.0

    def test_compound_interest_negative_raises(self) -> None:
        """Valores negativos deben lanzar error."""
        with pytest.raises(ValueError):
            compound_interest(-1000.0, 0.05, 10)
        with pytest.raises(ValueError):
            compound_interest(1000.0, -0.05, 10)
        with pytest.raises(ValueError):
            compound_interest(1000.0, 0.05, -1)

    def test_interest_earned_basic(self) -> None:
        """Intereses ganados = VF - capital"""
        interest = interest_earned(1000.0, 0.05, 10)
        assert abs(interest - 628.89) < 1.0

    def test_interest_earned_zero_rate(self) -> None:
        """Tasa 0% -> interés 0"""
        assert interest_earned(1000.0, 0.0, 10) == 0.0


class TestInteresDiarioMensual:
    """Tests de interés diario y mensual."""

    def test_daily_interest_basic(self) -> None:
        """Rendimiento en N días."""
        interest = daily_interest(1_000_000, 0.24, 30)
        assert interest > 0
        assert interest < 100_000  # Menor que un mes completo

    def test_daily_interest_zero_days(self) -> None:
        """0 días -> interés 0"""
        assert daily_interest(1_000_000, 0.24, 0) == 0.0

    def test_daily_interest_negative_raises(self) -> None:
        """Días negativo debe lanzar error."""
        with pytest.raises(ValueError):
            daily_interest(1_000_000, 0.24, -1)

    def test_ea_to_daily_negative_raises(self) -> None:
        """EA negativa debe lanzar error."""
        with pytest.raises(ValueError):
            ea_to_daily(-0.01)

    def test_amortization_max_periods_zero_raises(self) -> None:
        """Max períodos <= 0 debe lanzar error."""
        with pytest.raises(ValueError):
            amortization_table(1000, 0.02, 50_000, max_periods=0)
        with pytest.raises(ValueError):
            amortization_table(1000, 0.02, 50_000, max_periods=-1)

    def test_monthly_interest_basic(self) -> None:
        """Interés de un mes completo."""
        interest = monthly_interest(1_000_000, 0.24)
        mv = ea_to_mv(0.24)
        expected = 1_000_000 * mv
        assert abs(interest - expected) < 0.01


class TestYearsToDouble:
    """Tests de años para duplicar."""

    def test_years_to_double_basic(self) -> None:
        """EA 7.2% -> ~10 años (regla del 72)"""
        years = years_to_double(0.072)
        assert abs(years - 10.0) < 0.5

    def test_years_to_double_high_rate(self) -> None:
        """EA alta -> pocos años."""
        years = years_to_double(0.24)
        assert years < 4

    def test_years_to_double_zero_or_negative(self) -> None:
        """EA <= 0 -> infinito."""
        assert years_to_double(0) == float("inf")
        assert years_to_double(-0.01) == float("inf")


class TestAmortizacion:
    """Tests de tabla de amortización."""

    def test_amortization_ends_at_zero(self) -> None:
        """La amortización termina en balance 0."""
        table = amortization_table(1_000_000, 0.02, 50_000)
        assert table[-1]["balance"] == 0.0

    def test_amortization_ends_at_zero_high_rate(self) -> None:
        """Test con tasa alta y pago suficiente."""
        # Pago > interés inicial para que se pague
        table = amortization_table(100_000, 0.05, 10_000, max_periods=100)
        assert table[-1]["balance"] == 0.0

    def test_amortization_periods_count(self) -> None:
        """Número de períodos no excede max_periods."""
        table = amortization_table(1_000_000, 0.02, 10_000, max_periods=12)
        assert len(table) <= 12

    def test_amortization_interest_decreasing(self) -> None:
        """Interés decrece con cada pago."""
        table = amortization_table(1_000_000, 0.02, 50_000)
        for i in range(len(table) - 1):
            assert table[i]["interest"] >= table[i + 1]["interest"]

    def test_amortization_balance_decreasing(self) -> None:
        """Balance no crece."""
        table = amortization_table(1_000_000, 0.02, 50_000)
        for i in range(len(table) - 1):
            assert table[i]["balance"] >= table[i + 1]["balance"]

    def test_amortization_negative_balance_raises(self) -> None:
        """Balance negativo debe lanzar error."""
        with pytest.raises(ValueError):
            amortization_table(-1000, 0.02, 50_000)

    def test_amortization_negative_rate_raises(self) -> None:
        """Tasa negativa debe lanzar error."""
        with pytest.raises(ValueError):
            amortization_table(1000, -0.02, 50_000)

    def test_amortization_negative_payment_raises(self) -> None:
        """Pago negativo debe lanzar error."""
        with pytest.raises(ValueError):
            amortization_table(1000, 0.02, -50_000)


class TestTotalInterestCost:
    """Tests de costo total de intereses."""

    def test_total_interest_cost_basic(self) -> None:
        """Suma de intereses de la tabla."""
        table = amortization_table(1_000_000, 0.02, 50_000)
        total = total_interest_cost(table)
        assert total > 0
        # Verificar que coincide con suma manual
        manual_sum = sum(row["interest"] for row in table)
        assert abs(total - manual_sum) < 0.01

    def test_total_interest_cost_zero_rate(self) -> None:
        """Tasa 0% -> interés total 0."""
        table = amortization_table(1_000_000, 0.0, 100_000)
        assert total_interest_cost(table) == 0.0


class TestDebtFreeDate:
    """Tests de fecha de libre de deuda."""

    def test_debt_free_date_basic(self) -> None:
        """Fecha futura correcta."""
        start = date(2025, 1, 1)
        result = debt_free_date(start, 12)
        # 12 * 30 = 360 días desde Jan 1 = Dec 27 (2025 no es bisiesto)
        assert result == date(2025, 12, 27)

    def test_debt_free_date_zero_periods(self) -> None:
        """0 períodos -> misma fecha."""
        start = date(2025, 1, 1)
        result = debt_free_date(start, 0)
        assert result == start

    def test_debt_free_date_negative_raises(self) -> None:
        """Períodos negativos debe lanzar error."""
        with pytest.raises(ValueError):
            debt_free_date(date(2025, 1, 1), -1)


class TestMonthlyBudgetBalance:
    """Tests de balance mensual."""

    def test_monthly_budget_balance_positive(self) -> None:
        """Ingresos > gastos + deuda -> free_cash positivo."""
        result = monthly_budget_balance(5_000_000, 2_000_000, 1_000_000)
        assert result["free_cash"] == 2_000_000
        assert result["savings_rate"] == 40.0

    def test_monthly_budget_balance_zero_free_cash(self) -> None:
        """Ingresos = gastos + deuda -> free_cash 0."""
        result = monthly_budget_balance(3_000_000, 2_000_000, 1_000_000)
        assert result["free_cash"] == 0
        assert result["savings_rate"] == 0.0

    def test_monthly_budget_balance_negative_free_cash(self) -> None:
        """Ingresos < gastos + deuda -> free_cash negativo."""
        result = monthly_budget_balance(2_000_000, 2_500_000, 500_000)
        assert result["free_cash"] == -1_000_000
        assert result["savings_rate"] == -50.0

    def test_monthly_budget_balance_zero_income(self) -> None:
        """Ingresos 0 -> savings_rate 0."""
        result = monthly_budget_balance(0, 1_000_000, 500_000)
        assert result["savings_rate"] == 0.0

    def test_monthly_budget_balance_negative_values_raise(self) -> None:
        """Valores negativos deben lanzar error."""
        with pytest.raises(ValueError):
            monthly_budget_balance(-1_000_000, 2_000_000, 1_000_000)
        with pytest.raises(ValueError):
            monthly_budget_balance(3_000_000, -1_000_000, 1_000_000)
        with pytest.raises(ValueError):
            monthly_budget_balance(3_000_000, 2_000_000, -1_000_000)
