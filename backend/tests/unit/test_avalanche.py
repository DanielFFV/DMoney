"""Tests para la estrategia avalancha de pago de deudas."""

import pytest

from app.core.avalanche_strategy import (
    run_avalanche_analysis,
    get_next_avalanche_action,
    _simulate,
)


class TestAvalancheStrategy:
    """Tests unitarios para la estrategia avalancha."""

    def test_avalanche_beats_minimums(self):
        """La avalancha debe pagar menos intereses que solo mínimos."""
        debts = [
            {"balance": 1_000_000, "ea": 0.30, "monthly": 50_000, "name": "deuda1"},
            {"balance": 500_000, "ea": 0.20, "monthly": 30_000, "name": "deuda2"},
        ]
        result = run_avalanche_analysis(debts, extra_monthly=100_000)
        assert result["avalanche"]["total_interest"] < result["minimums"]["total_interest"]

    def test_avalanche_beats_snowball(self):
        """La avalancha debe pagar menos o igual intereses que bola de nieve."""
        debts = [
            {"balance": 1_000_000, "ea": 0.30, "monthly": 50_000, "name": "deuda1"},
            {"balance": 500_000, "ea": 0.20, "monthly": 30_000, "name": "deuda2"},
        ]
        result = run_avalanche_analysis(debts, extra_monthly=100_000)
        assert result["avalanche"]["total_interest"] <= result["snowball"]["total_interest"]

    def test_snowball_beats_minimums(self):
        """Bola de nieve debe pagar menos intereses que solo mínimos."""
        debts = [
            {"balance": 1_000_000, "ea": 0.30, "monthly": 50_000, "name": "deuda1"},
            {"balance": 500_000, "ea": 0.20, "monthly": 30_000, "name": "deuda2"},
        ]
        result = run_avalanche_analysis(debts, extra_monthly=100_000)
        assert result["snowball"]["total_interest"] < result["minimums"]["total_interest"]

    def test_empty_debts_returns_empty_dict(self):
        """Lista vacía de deudas retorna dict vacío."""
        result = run_avalanche_analysis([], extra_monthly=100_000)
        assert result == {}

    def test_get_next_avalanche_action_returns_highest_ea(self):
        """Debe retornar la deuda con mayor EA para el pago extra."""
        debts = [
            {"balance": 1_000_000, "ea": 0.30, "monthly": 50_000, "name": "tarjeta_alta"},
            {"balance": 500_000, "ea": 0.20, "monthly": 30_000, "name": "tarjeta_baja"},
        ]
        action = get_next_avalanche_action(debts, extra_monthly=100_000)
        assert action["name"] == "tarjeta_alta"
        assert action["ea"] == 0.30
        assert action["extra_payment"] == 100_000

    def test_get_next_avalanche_action_empty_debts(self):
        """Sin deudas activas retorna dict vacío."""
        action = get_next_avalanche_action([], extra_monthly=100_000)
        assert action == {}

    def test_get_next_avalanche_action_only_closed_debts(self):
        """Solo deudas con balance > 0 son consideradas."""
        debts = [
            {"balance": 0, "ea": 0.30, "monthly": 50_000, "name": "pagada"},
            {"balance": 500_000, "ea": 0.20, "monthly": 30_000, "name": "activa"},
        ]
        action = get_next_avalanche_action(debts, extra_monthly=100_000)
        assert action["name"] == "activa"

    def test_simulate_avalanche_strategy(self):
        """Test interno de simulación avalancha."""
        debts = [
            {"balance": 1_000_000, "ea": 0.30, "monthly": 50_000, "name": "d1"},
            {"balance": 500_000, "ea": 0.20, "monthly": 30_000, "name": "d2"},
        ]
        result = _simulate(debts, extra_monthly=100_000, strategy="avalanche")
        assert "months" in result
        assert "total_interest" in result
        assert "timeline" in result
        assert result["months"] > 0
        assert result["total_interest"] >= 0

    def test_simulate_snowball_strategy(self):
        """Test interno de simulación bola de nieve."""
        debts = [
            {"balance": 1_000_000, "ea": 0.30, "monthly": 50_000, "name": "d1"},
            {"balance": 500_000, "ea": 0.20, "monthly": 30_000, "name": "d2"},
        ]
        result = _simulate(debts, extra_monthly=100_000, strategy="snowball")
        assert "months" in result
        assert "total_interest" in result
        assert "timeline" in result

    def test_simulate_minimums_strategy(self):
        """Test interno de simulación solo mínimos."""
        debts = [
            {"balance": 1_000_000, "ea": 0.30, "monthly": 50_000, "name": "d1"},
            {"balance": 500_000, "ea": 0.20, "monthly": 30_000, "name": "d2"},
        ]
        result = _simulate(debts, extra_monthly=0, strategy="avalanche")  # minimums uses avalanche ordering but extra=0
        assert "months" in result
        assert "total_interest" in result

    def test_run_avalanche_analysis_includes_all_keys(self):
        """El resultado debe incluir todas las claves esperadas."""
        debts = [
            {"balance": 1_000_000, "ea": 0.30, "monthly": 50_000, "name": "d1"},
            {"balance": 500_000, "ea": 0.20, "monthly": 30_000, "name": "d2"},
        ]
        result = run_avalanche_analysis(debts, extra_monthly=100_000)
        
        expected_keys = {
            "minimums", "snowball", "avalanche",
            "savings_vs_min", "months_saved", "savings_vs_snow",
            "order", "extra_monthly"
        }
        assert set(result.keys()) == expected_keys

    def test_order_is_sorted_by_ea_descending(self):
        """El orden recomendado debe ser por EA descendente."""
        debts = [
            {"balance": 1_000_000, "ea": 0.20, "monthly": 50_000, "name": "d1"},
            {"balance": 500_000, "ea": 0.30, "monthly": 30_000, "name": "d2"},
            {"balance": 300_000, "ea": 0.25, "monthly": 20_000, "name": "d3"},
        ]
        result = run_avalanche_analysis(debts, extra_monthly=100_000)
        order_names = [d["name"] for d in result["order"]]
        assert order_names == ["d2", "d3", "d1"]

    def test_savings_calculations_are_correct(self):
        """Los ahorros calculados deben ser correctos."""
        debts = [
            {"balance": 1_000_000, "ea": 0.30, "monthly": 50_000, "name": "d1"},
            {"balance": 500_000, "ea": 0.20, "monthly": 30_000, "name": "d2"},
        ]
        result = run_avalanche_analysis(debts, extra_monthly=100_000)
        
        savings_vs_min = result["minimums"]["total_interest"] - result["avalanche"]["total_interest"]
        assert result["savings_vs_min"] == round(savings_vs_min, 0)
        
        savings_vs_snow = result["snowball"]["total_interest"] - result["avalanche"]["total_interest"]
        assert result["savings_vs_snow"] == round(savings_vs_snow, 0)
        
        months_saved = result["minimums"]["months"] - result["avalanche"]["months"]
        assert result["months_saved"] == months_saved


if __name__ == "__main__":
    pytest.main([__file__, "-v"])