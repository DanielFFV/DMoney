"""
Tests unitarios para davibank_cost_model.py - modelo de costos Davibank con parámetros editables.
"""

import pytest

from app.core.colombia_payroll import Constants
from app.core.davibank_cost_model import calculate_davibank_monthly_cost


class TestDavibankCostModel:
    """Tests del modelo de costos Davibank."""

    def test_davibank_cost_from_real_statement(self) -> None:
        """Valores de 3 extractos reales para validación."""
        # Crear constants con valores de Davibank (simulando carga desde BD)
        const = Constants(
            year=2025,
            smmlv=1_423_500,
            aux_transporte=200_000,
            uvt=49_799,
            davibank_fee=15_900,
            davibank_insurance=2_500,
            davibank_mv_rate=0.0215,
            davibank_ea_rate=0.2875,
        )

        # Balance de 5,000,000 COP
        cost = calculate_davibank_monthly_cost(5_000_000, const)

        # cuota_manejo = 15,900
        # seguro = 2,500
        # interes_mv = 5,000,000 * 0.0215 = 107,500
        # total = 15,900 + 2,500 + 107,500 = 125,900
        assert cost["cuota_manejo"] == 15_900
        assert cost["seguro"] == 2_500
        assert cost["interes_mv"] == 107_500
        assert cost["total"] == 125_900

    def test_davibank_cost_zero_balance(self) -> None:
        """Costo con balance 0 solo incluye cuota manejo y seguro."""
        const = Constants(
            year=2025,
            smmlv=1_423_500,
            aux_transporte=200_000,
            uvt=49_799,
            davibank_fee=15_900,
            davibank_insurance=2_500,
            davibank_mv_rate=0.0215,
            davibank_ea_rate=0.2875,
        )

        cost = calculate_davibank_monthly_cost(0, const)

        assert cost["cuota_manejo"] == 15_900
        assert cost["seguro"] == 2_500
        assert cost["interes_mv"] == 0
        assert cost["total"] == 18_400

    def test_davibank_cost_negative_balance_raises(self) -> None:
        """Balance negativo debe lanzar error."""
        const = Constants(
            year=2025,
            smmlv=1_423_500,
            aux_transporte=200_000,
            uvt=49_799,
            davibank_fee=15_900,
            davibank_insurance=2_500,
            davibank_mv_rate=0.0215,
            davibank_ea_rate=0.2875,
        )

        with pytest.raises(ValueError, match="Balance no puede ser negativo"):
            calculate_davibank_monthly_cost(-1_000_000, const)

    def test_davibank_cost_returns_all_keys(self) -> None:
        """Resultado debe tener las 4 claves esperadas."""
        const = Constants(
            year=2025,
            smmlv=1_423_500,
            aux_transporte=200_000,
            uvt=49_799,
            davibank_fee=15_900,
            davibank_insurance=2_500,
            davibank_mv_rate=0.0215,
            davibank_ea_rate=0.2875,
        )

        cost = calculate_davibank_monthly_cost(1_000_000, const)

        assert set(cost.keys()) == {"cuota_manejo", "seguro", "interes_mv", "total"}
        assert all(isinstance(v, int) for v in cost.values())

    def test_davibank_cost_mv_rate_zero(self) -> None:
        """Tasa MV 0% -> solo cuota manejo + seguro."""
        const = Constants(
            year=2025,
            smmlv=1_423_500,
            aux_transporte=200_000,
            uvt=49_799,
            davibank_fee=15_900,
            davibank_insurance=2_500,
            davibank_mv_rate=0.0,
            davibank_ea_rate=0.0,
        )

        cost = calculate_davibank_monthly_cost(10_000_000, const)

        assert cost["interes_mv"] == 0
        assert cost["total"] == 15_900 + 2_500

    def test_davibank_cost_different_values(self) -> None:
        """Test con diferentes valores de tarifas."""
        const = Constants(
            year=2025,
            smmlv=1_423_500,
            aux_transporte=200_000,
            uvt=49_799,
            davibank_fee=20_000,
            davibank_insurance=3_000,
            davibank_mv_rate=0.03,
            davibank_ea_rate=0.42,
        )

        # Balance 2,000,000
        cost = calculate_davibank_monthly_cost(2_000_000, const)

        # cuota_manejo = 20,000
        # seguro = 3,000
        # interes_mv = 2,000,000 * 0.03 = 60,000
        # total = 83,000
        assert cost["cuota_manejo"] == 20_000
        assert cost["seguro"] == 3_000
        assert cost["interes_mv"] == 60_000
        assert cost["total"] == 83_000