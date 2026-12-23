"""
Tests unitarios para financial_calc.py
"""

from decimal import Decimal

import pytest

from app.core.financial_calc import (
    calcular_cuota_fija,
    calcular_interes_total,
    ea_to_daily,
    ea_to_mv,
    mv_to_ea,
    redondear_cop,
    tabla_amortizacion,
)


class TestTasaConversiones:
    """Tests de conversión de tasas."""
    
    def test_ea_to_mv_basic(self):
        """EA 24% -> MV ~1.8087%"""
        ea = Decimal('0.24')
        mv = ea_to_mv(ea)
        assert mv > Decimal('0.018')
        assert mv < Decimal('0.0181')
    
    def test_mv_to_ea_basic(self):
        """MV 1.8087% -> EA ~24%"""
        mv = Decimal('0.018087')
        ea = mv_to_ea(mv)
        assert ea > Decimal('0.239')
        assert ea < Decimal('0.241')
    
    def test_ea_mv_roundtrip(self):
        """EA -> MV -> EA debe ser estable."""
        ea_original = Decimal('0.24')
        mv = ea_to_mv(ea_original)
        ea_back = mv_to_ea(mv)
        diff = abs(ea_original - ea_back) / ea_original
        assert diff < Decimal('0.0001')  # < 0.01%
    
    def test_ea_to_mv_zero(self):
        """EA 0% -> MV 0%"""
        assert ea_to_mv(Decimal('0')) == Decimal('0')
    
    def test_ea_to_mv_negative_raises(self):
        """EA negativa debe lanzar error."""
        with pytest.raises(ValueError):
            ea_to_mv(Decimal('-0.01'))
    
    def test_ea_to_daily(self):
        """EA a tasa diaria."""
        ea = Decimal('0.24')
        daily = ea_to_daily(ea, 365)
        assert daily > Decimal('0')
        assert daily < Decimal('0.001')


class TestCuotaFija:
    """Tests de cálculo de cuota fija."""
    
    def test_cuota_sin_interes(self):
        """Sin interés: división entera con techo."""
        cuota = calcular_cuota_fija(100000, Decimal('0'), 12)
        assert cuota == 8334  # 100000/12 = 8333.33 -> techo = 8334
    
    def test_cuota_con_interes(self):
        """Con interés: sistema francés."""
        principal = 1_000_000
        ea = Decimal('0.24')
        mv = ea_to_mv(ea)
        cuota = calcular_cuota_fija(principal, mv, 12)
        # Valor exacto calculado: 93,453
        assert cuota == 93453
    
    def test_cuota_principal_negativo_raises(self):
        with pytest.raises(ValueError):
            calcular_cuota_fija(-1000, Decimal('0.01'), 12)
    
    def test_cuota_tasa_negativa_raises(self):
        with pytest.raises(ValueError):
            calcular_cuota_fija(1000, Decimal('-0.01'), 12)
    
    def test_cuota_cuotas_cero_raises(self):
        with pytest.raises(ValueError):
            calcular_cuota_fija(1000, Decimal('0.01'), 0)


class TestTablaAmortizacion:
    """Tests de tabla de amortización."""
    
    def test_tabla_termina_en_cero(self):
        """Último saldo siempre 0."""
        principal = 1_000_000
        ea = Decimal('0.24')
        mv = ea_to_mv(ea)
        tabla = tabla_amortizacion(principal, mv, 12)
        assert tabla[-1]["saldo"] == 0
    
    def test_tabla_suma_capital_igual_principal(self):
        """Suma de capital = principal."""
        principal = 1_000_000
        ea = Decimal('0.24')
        mv = ea_to_mv(ea)
        tabla = tabla_amortizacion(principal, mv, 12)
        total_capital = sum(row["capital"] for row in tabla)
        assert total_capital == principal
    
    def test_tabla_cuota_fija_constante(self):
        """Todas las cuotas iguales (excepto ajuste final)."""
        principal = 1_000_000
        ea = Decimal('0.24')
        mv = ea_to_mv(ea)
        tabla = tabla_amortizacion(principal, mv, 12)
        cuota_base = tabla[0]["cuota"]
        for row in tabla[:-1]:  # Excepto última que puede tener ajuste
            assert row["cuota"] == cuota_base
    
    def test_tabla_interes_no_negativo(self):
        """Interés nunca negativo."""
        principal = 1_000_000
        ea = Decimal('0.24')
        mv = ea_to_mv(ea)
        tabla = tabla_amortizacion(principal, mv, 12)
        for row in tabla:
            assert row["interes"] >= 0
    
    def test_total_pagado_mayor_igual_principal(self):
        """Total pagado >= principal (interés >= 0)."""
        principal = 1_000_000
        ea = Decimal('0.24')
        mv = ea_to_mv(ea)
        tabla = tabla_amortizacion(principal, mv, 12)
        total = sum(row["cuota"] for row in tabla)
        assert total >= principal


class TestRedondeo:
    """Tests de redondeo bancario."""
    
    def test_redondear_cop_basico(self):
        assert redondear_cop(Decimal('100.4')) == 100
        assert redondear_cop(Decimal('100.5')) == 100  # Bancario: .5 -> par
        assert redondear_cop(Decimal('100.6')) == 101
        assert redondear_cop(Decimal('101.5')) == 102  # Bancario: .5 -> par


class TestCalcularInteresTotal:
    """Tests de interés total."""
    
    def test_interes_total_positivo(self):
        principal = 1_000_000
        ea = Decimal('0.24')
        mv = ea_to_mv(ea)
        interes = calcular_interes_total(principal, mv, 12)
        assert interes > 0
        # Valor exacto calculado: 121,431
        assert interes == 121431
    
    def test_interes_total_cero_tasa(self):
        principal = 1_000_000
        interes = calcular_interes_total(principal, Decimal('0'), 12)
        assert interes == 0