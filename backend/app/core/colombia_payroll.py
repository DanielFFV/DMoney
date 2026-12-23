"""
Reglas de nómina Colombia con constantes por año-vigencia.

Carga constantes desde la tabla annual_constants (SMLMV, UVT, auxilio transporte, tarifas Davibank).
Todos los cálculos retornan enteros (COP).
"""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.constants import AnnualConstants


@dataclass(frozen=True)
class Constants:
    """Constantes anuales para cálculos de nómina y costos Davibank."""
    year: int
    smmlv: int
    aux_transporte: int
    uvt: int
    # Tarifas Davibank (basadas en ≥3 extractos reales)
    davibank_fee: int  # Cuota de manejo mensual (COP)
    davibank_insurance: int  # Seguro de vida/protección mensual (COP)
    davibank_mv_rate: float  # Tasa M.V. (Mensual Vencida) como decimal
    davibank_ea_rate: float  # Tasa E.A. (Efectiva Anual) como decimal


async def get_constants(session: AsyncSession, year: int) -> Constants:
    """
    Obtiene las constantes para un año desde la BD.

    Args:
        session: Sesión de base de datos async
        year: Año de vigencia

    Returns:
        Constants con todos los valores para el año

    Raises:
        ValueError: Si no hay constantes para el año solicitado
    """
    stmt = select(AnnualConstants).where(AnnualConstants.year == year)
    result = await session.execute(stmt)
    row = result.scalar_one_or_none()

    if row is None:
        raise ValueError(f"No hay constantes configuradas para el año {year}")

    return Constants(
        year=row.year,
        smmlv=row.smmlv,
        aux_transporte=row.aux_transporte,
        uvt=row.uvt,
        davibank_fee=row.davibank_fee,
        davibank_insurance=row.davibank_insurance,
        davibank_mv_rate=float(row.davibank_mv_rate),
        davibank_ea_rate=float(row.davibank_ea_rate),
    )


def calc_ibc(base_salary: int, constants: Constants, days_worked: int = 30) -> int:
    """
    Calcula el IBC (Ingreso Base de Cotización) prorrateado por días trabajados.

    Reglas:
    - Si salario <= 2 SMLMV: IBC = salario + auxilio transporte (ambos prorrateados)
    - Si salario > 2 SMLMV: IBC = salario (sin auxilio transporte, prorrateado)

    Args:
        base_salary: Salario base mensual en COP
        constants: Constantes del año vigente
        days_worked: Días laborados en el período (default 30)

    Returns:
        IBC en COP (entero, prorrateado)
    """
    two_smlmv = constants.smmlv * 2

    # Prorratear salario base y auxilio transporte por días trabajados
    prorated_salary = (base_salary * days_worked) // 30

    if base_salary <= two_smlmv:
        prorated_transport = (constants.aux_transporte * days_worked) // 30
        return prorated_salary + prorated_transport
    return prorated_salary


def calc_health(ibc: int, constants: Constants) -> int:
    """
    Calcula aporte a salud (4% del IBC).

    Args:
        ibc: Ingreso Base de Cotización en COP
        constants: Constantes del año vigente

    Returns:
        Aporte salud en COP (entero, redondeado al más cercano)
    """
    return int(round(ibc * 4 / 100))


def calc_pension(ibc: int, constants: Constants) -> int:
    """
    Calcula aporte a pensión (4% del IBC).

    Args:
        ibc: Ingreso Base de Cotización en COP
        constants: Constantes del año vigente

    Returns:
        Aporte pensión en COP (entero, redondeado al más cercano)
    """
    return int(round(ibc * 4 / 100))


def calc_solidarity(ibc: int, constants: Constants) -> int:
    """
    Calcula aporte al Fondo de Solidaridad Pensional.

    Reglas (Ley 100 de 1993):
    - IBC <= 4 SMLMV: 0%
    - 4 SMLMV < IBC <= 16 SMLMV: 1%
    - IBC > 16 SMLMV: 2%

    Args:
        ibc: Ingreso Base de Cotización en COP
        constants: Constantes del año vigente

    Returns:
        Aporte solidaridad en COP (entero, redondeado al más cercano)
    """
    four_smlmv = constants.smmlv * 4
    sixteen_smlmv = constants.smmlv * 16

    if ibc <= four_smlmv:
        return 0
    elif ibc <= sixteen_smlmv:
        return int(round(ibc * 1 / 100))
    else:
        return int(round(ibc * 2 / 100))


def calc_retention(gross_monthly: int, constants: Constants) -> int:
    """
    Calcula retención en la fuente (retefuente) usando tabla UVT.

    Tabla UVT 2025 (Decreto 1625 de 2016 actualizado):
    - Base gravable en UVT = (Ingreso - costos) / UVT
    - Costos = 25% del ingreso (máximo 5,040 UVT)
    - Tarifas progresivas sobre base gravable en UVT

    Args:
        gross_monthly: Ingreso bruto mensual en COP
        constants: Constantes del año vigente

    Returns:
        Retención mensual en COP (entero)
    """
    uvt = constants.uvt

    # Ingreso anual
    annual_gross = gross_monthly * 12

    # Costos laborales: 25% del ingreso anual, tope 5,040 UVT
    costos = min((annual_gross * 25) // 100, 5040 * uvt)

    # Base gravable anual en COP
    base_gravable_cop = annual_gross - costos

    # Base gravable en UVT (entero)
    base_gravable_uvt = base_gravable_cop // uvt

    if base_gravable_uvt <= 0:
        return 0

    # Tabla de retención UVT 2025 (tarifas anuales)
    # Tramos: (límite UVT, tarifa %, exceso UVT, cuota fija UVT * 100 para evitar decimales)
    # Los valores de cuota fija se multiplican por 100 para trabajar con enteros
    brackets = [
        (95, 0, 0, 0),           # 0 - 95 UVT: 0%
        (150, 19, 95, 0),        # 95 - 150 UVT: 19% del exceso sobre 95
        (360, 28, 150, 1045),    # 150 - 360 UVT: 28% del exceso sobre 150 + 10.45 UVT
        (640, 33, 360, 6925),    # 360 - 640 UVT: 33% del exceso sobre 360 + 69.25 UVT
        (945, 35, 640, 16165),   # 640 - 945 UVT: 35% del exceso sobre 640 + 161.65 UVT
        (2300, 37, 945, 26840),  # 945 - 2300 UVT: 37% del exceso sobre 945 + 268.40 UVT
        (float("inf"), 39, 2300, 76965),  # > 2300 UVT: 39% del exceso sobre 2300 + 769.65 UVT
    ]

    annual_retention_uvt_x100 = 0
    for limit, rate, excess_base, fixed_uvt_x100 in brackets:
        if base_gravable_uvt <= limit:
            if rate > 0:
                # (exceso * tasa) + cuota_fija, todo en centésimas de UVT
                # rate is percentage (e.g., 19 for 19%), so excess * rate gives hundredths of UVT
                excess = base_gravable_uvt - excess_base
                annual_retention_uvt_x100 = fixed_uvt_x100 + excess * rate
            break

    # Retención mensual en COP = (retención_anual_en_UVT_x100 * UVT) / (12 * 100)
    monthly_retention_cop = (annual_retention_uvt_x100 * uvt) // (12 * 100)

    return monthly_retention_cop


def calculate_payslip(
    base_salary: int,
    constants: Constants,
    *,
    overtime_day: int = 0,
    overtime_night: int = 0,
    overtime_holiday: int = 0,
    bonus: int = 0,
    commissions: int = 0,
    other_earnings: int = 0,
    days_worked: int = 30,
    union_dues: int = 0,
    loan_installments: int = 0,
    other_deductions: int = 0,
) -> dict[str, int]:
    """
    Calcula desprendible de nómina completo.

    Args:
        base_salary: Salario base mensual en COP
        constants: Constantes del año vigente
        overtime_day: Horas extra diurnas en COP
        overtime_night: Horas extra nocturnas en COP
        overtime_holiday: Horas extra festivas en COP
        bonus: Bonificaciones en COP
        commissions: Comisiones en COP
        other_earnings: Otros devengados en COP
        days_worked: Días laborados en el período
        union_dues: Deducción sindicato en COP
        loan_installments: Cuotas de préstamo en COP
        other_deductions: Otras deducciones en COP

    Returns:
        Diccionario con todos los componentes de la nómina (enteros COP)
    """
    # Calcular auxilio transporte (proporcional a días trabajados)
    if base_salary <= constants.smmlv * 2:
        transport_allowance = (constants.aux_transporte * days_worked) // 30
    else:
        transport_allowance = 0

    # Devengados
    total_earnings = (
        base_salary
        + transport_allowance
        + overtime_day
        + overtime_night
        + overtime_holiday
        + bonus
        + commissions
        + other_earnings
    )

    # IBC para aportes (solo salario base + auxilio transporte si aplica, prorrateado)
    ibc = calc_ibc(base_salary, constants, days_worked)

    # Aportes (sobre IBC)
    health = calc_health(ibc, constants)
    pension = calc_pension(ibc, constants)
    solidarity = calc_solidarity(ibc, constants)

    # Retención en la fuente (sobre salario base + auxilio transporte mensual regular)
    # No usar total_earnings que incluye horas extra, bonos, comisiones (variable)
    regular_monthly_gross = base_salary + transport_allowance
    withholding = calc_retention(regular_monthly_gross, constants)

    # Total deducciones
    total_deductions = (
        health
        + pension
        + solidarity
        + withholding
        + union_dues
        + loan_installments
        + other_deductions
    )

    # Neto a pagar
    net_pay = total_earnings - total_deductions

    return {
        "gross_total": total_earnings,
        "net_pay": net_pay,
        "basic_salary": base_salary,
        "transport_allowance": transport_allowance,
        "overtime_day": overtime_day,
        "overtime_night": overtime_night,
        "overtime_holiday": overtime_holiday,
        "bonus": bonus,
        "commissions": commissions,
        "other_earnings": other_earnings,
        "ibc": ibc,
        "health": health,
        "pension": pension,
        "solidarity": solidarity,
        "withholding": withholding,
        "union_dues": union_dues,
        "loan_installments": loan_installments,
        "other_deductions": other_deductions,
        "total_deductions": total_deductions,
        "days_worked": days_worked,
    }