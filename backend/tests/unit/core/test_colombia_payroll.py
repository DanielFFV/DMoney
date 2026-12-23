"""
Tests unitarios para colombia_payroll.py - reglas de nómina Colombia con constantes por vigencia.
"""

from datetime import UTC, datetime

import pytest

from app.core.colombia_payroll import (
    Constants,
    calc_health,
    calc_ibc,
    calc_pension,
    calc_retention,
    calc_solidarity,
    calculate_payslip,
    get_constants,
)
from app.models.constants import AnnualConstants


@pytest.fixture
async def constants_2025(session) -> Constants:
    """Fixture que crea y guarda constantes 2025 en la BD de prueba."""
    const = AnnualConstants(
        year=2025,
        smmlv=1_423_500,
        aux_transporte=200_000,
        uvt=49_799,
        davibank_fee=15_000,
        davibank_insurance=5_000,
        davibank_mv_rate=0.0193,
        davibank_ea_rate=0.2569,
        valid_from=datetime(2025, 1, 1, tzinfo=UTC),
        valid_to=datetime(2025, 12, 31, 23, 59, 59, tzinfo=UTC),
        source_url="https://www.mincitos.gov.co",
        source_description="Decreto 1625 de 2016 y resoluciones 2025",
    )
    session.add(const)
    await session.commit()
    await session.refresh(const)

    return Constants(
        year=const.year,
        smmlv=const.smmlv,
        aux_transporte=const.aux_transporte,
        uvt=const.uvt,
        davibank_fee=const.davibank_fee,
        davibank_insurance=const.davibank_insurance,
        davibank_mv_rate=const.davibank_mv_rate,
        davibank_ea_rate=const.davibank_ea_rate,
    )


class TestConstants:
    """Tests de constantes anuales."""

    @pytest.mark.asyncio
    async def test_smlmv_2025(self, constants_2025: Constants):
        """SMLMV 2025 = 1,423,500 COP"""
        const = constants_2025
        assert const.smmlv == 1_423_500
        assert const.aux_transporte == 200_000
        assert const.uvt == 49_799

    @pytest.mark.asyncio
    async def test_get_constants_from_db(self, session, constants_2025: Constants):
        """get_constants lee correctamente desde la BD."""
        const = await get_constants(session, 2025)
        assert const.smmlv == 1_423_500
        assert const.aux_transporte == 200_000
        assert const.uvt == 49_799

    @pytest.mark.asyncio
    async def test_get_constants_not_found(self, session):
        """get_constants lanza error si no hay constantes para el año."""
        with pytest.raises(ValueError, match="No hay constantes configuradas para el año 2026"):
            await get_constants(session, 2026)

    def test_constants_type(self, constants_2025: Constants):
        """Constants es un objeto con los campos esperados."""
        const = constants_2025
        assert isinstance(const, Constants)
        assert hasattr(const, "smmlv")
        assert hasattr(const, "aux_transporte")
        assert hasattr(const, "uvt")
        assert hasattr(const, "davibank_fee")
        assert hasattr(const, "davibank_insurance")
        assert hasattr(const, "davibank_mv_rate")
        assert hasattr(const, "davibank_ea_rate")


class TestIBC:
    """Tests de cálculo de IBC (Ingreso Base de Cotización)."""

    def test_ibc_basic_salary_only(self, constants_2025: Constants):
        """IBC = salario base cuando no hay auxilio transporte."""
        const = constants_2025
        # Salario > 2 SMLMV no tiene auxilio transporte
        ibc = calc_ibc(3_000_000, const)
        assert ibc == 3_000_000

    def test_ibc_with_transport_allowance(self, constants_2025: Constants):
        """IBC incluye auxilio transporte cuando salario <= 2 SMLMV."""
        const = constants_2025
        # 2 SMLMV = 2,847,000
        # Salario 1,500,000 <= 2 SMLMV -> incluye auxilio
        ibc = calc_ibc(1_500_000, const)
        assert ibc == 1_500_000 + 200_000  # 1,700,000

    def test_ibc_exactly_2_smlmv(self, constants_2025: Constants):
        """IBC en el límite exacto de 2 SMLMV incluye auxilio."""
        const = constants_2025
        ibc = calc_ibc(2_847_000, const)
        assert ibc == 2_847_000 + 200_000  # 3,047,000

    def test_ibc_just_above_2_smlmv(self, constants_2025: Constants):
        """IBC justo arriba de 2 SMLMV NO incluye auxilio."""
        const = constants_2025
        ibc = calc_ibc(2_847_001, const)
        assert ibc == 2_847_001


class TestSaludPension:
    """Tests de salud y pensión (4% cada una)."""

    def test_salud_pension_4_percent(self, constants_2025: Constants):
        """Salud y pensión son 4% del IBC."""
        const = constants_2025
        ibc = 1_423_500  # 1 SMLMV
        assert calc_health(ibc, const) == 56_940  # 1,423,500 * 0.04
        assert calc_pension(ibc, const) == 56_940

    def test_salud_pension_higher_salary(self, constants_2025: Constants):
        """Salud y pensión con salario mayor."""
        const = constants_2025
        ibc = 5_000_000
        expected = int(5_000_000 * 0.04)  # 200,000
        assert calc_health(ibc, const) == expected
        assert calc_pension(ibc, const) == expected

    def test_salud_pension_returns_int(self, constants_2025: Constants):
        """Resultado es entero (COP)."""
        const = constants_2025
        result = calc_health(1_423_500, const)
        assert isinstance(result, int)


class TestSolidaridad:
    """Tests de fondo de solidaridad pensional (1-2% si IBC > 4 SMLMV)."""

    def test_solidaridad_zero_below_4_smlmv(self, constants_2025: Constants):
        """Solidaridad = 0 cuando IBC <= 4 SMLMV."""
        const = constants_2025
        # 4 SMLMV = 5,694,000
        ibc = 5_694_000
        assert calc_solidarity(ibc, const) == 0

    def test_solidaridad_1_percent_between_4_and_16_smlmv(self, constants_2025: Constants):
        """Solidaridad = 1% cuando 4 SMLMV < IBC <= 16 SMLMV."""
        const = constants_2025
        # 5 SMLMV = 7,117,500
        ibc = 7_117_500
        expected = int(ibc * 0.01)  # 71,175
        assert calc_solidarity(ibc, const) == expected

    def test_solidaridad_2_percent_above_16_smlmv(self, constants_2025: Constants):
        """Solidaridad = 2% cuando IBC > 16 SMLMV."""
        const = constants_2025
        # 17 SMLMV = 24,199,500
        ibc = 25_000_000
        expected = int(ibc * 0.02)  # 500,000
        assert calc_solidarity(ibc, const) == expected


class TestRetencionFuente:
    """Tests de retención en la fuente (retefuente) usando tabla UVT."""

    def test_retencion_zero_below_threshold(self, constants_2025: Constants):
        """Retención = 0 cuando ingreso gravable bajo."""
        const = constants_2025
        # Umbral: 95 UVT * 49,799 = 4,730,905 COP anual = ~394,242 COP mensual
        # Usamos un ingreso mensual bajo que dé base gravable <= 95 UVT anual
        gross = 300_000  # 3.6M anual, costos = 900k, base = 2.7M = 54 UVT < 95 UVT
        assert calc_retention(gross, const) == 0

    def test_retencion_first_bracket(self, constants_2025: Constants):
        """Retención en primer tramo UVT."""
        const = constants_2025
        # Ingreso que genera retención en primer tramo
        gross = 6_000_000
        ret = calc_retention(gross, const)
        assert ret > 0
        assert isinstance(ret, int)

    def test_retencion_returns_int(self, constants_2025: Constants):
        """Resultado es entero (COP)."""
        const = constants_2025
        result = calc_retention(10_000_000, const)
        assert isinstance(result, int)


class TestCalculatePayslip:
    """Tests del cálculo completo de nómina."""

    def test_payslip_basic(self, constants_2025: Constants):
        """Nómina básica con salario 1 SMLMV."""
        const = constants_2025
        slip = calculate_payslip(1_423_500, constants=const)

        assert "gross_total" in slip
        assert "net_pay" in slip
        assert "health" in slip
        assert "pension" in slip
        assert "solidarity" in slip
        assert "withholding" in slip
        assert "transport_allowance" in slip
        assert "ibc" in slip

        # Verificar que net_pay <= gross_total
        assert slip["net_pay"] <= slip["gross_total"]

        # Verificar componentes
        # IBC = 1,423,500 + 200,000 = 1,623,500 (incluye auxilio transporte para <= 2 SMLMV)
        # Salud = 4% de IBC = 64,940
        # Pensión = 4% de IBC = 64,940
        assert slip["health"] == 64_940
        assert slip["pension"] == 64_940
        assert slip["solidarity"] == 0  # 1 SMLMV < 4 SMLMV
        assert slip["transport_allowance"] == 200_000  # <= 2 SMLMV
        assert slip["ibc"] == 1_623_500

    def test_payslip_high_salary_no_transport(self, constants_2025: Constants):
        """Nómina con salario alto (>2 SMLMV) sin auxilio transporte."""
        const = constants_2025
        slip = calculate_payslip(5_000_000, constants=const)

        assert slip["transport_allowance"] == 0
        assert slip["ibc"] == 5_000_000
        assert slip["health"] == 200_000
        assert slip["pension"] == 200_000
        assert slip["solidarity"] == 0  # 5M < 4 SMLMV (5.69M)

    def test_payslip_very_high_salary_with_solidarity(self, constants_2025: Constants):
        """Nómina con salario muy alto (>16 SMLMV) con solidaridad 2%."""
        const = constants_2025
        slip = calculate_payslip(30_000_000, constants=const)

        assert slip["transport_allowance"] == 0
        assert slip["solidarity"] == 600_000  # 30M * 2%
        assert slip["health"] == 1_200_000  # 30M * 4%
        assert slip["pension"] == 1_200_000  # 30M * 4%

    def test_payslip_all_values_int(self, constants_2025: Constants):
        """Todos los valores de la nómina son enteros."""
        const = constants_2025
        slip = calculate_payslip(5_000_000, constants=const)

        for key, value in slip.items():
            assert isinstance(value, int), f"{key} should be int, got {type(value)}"