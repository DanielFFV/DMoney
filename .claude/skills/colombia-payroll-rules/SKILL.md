---
name: colombia-payroll-rules
description: Salud, pensión, solidaridad, tabla DIAN en UVT, parámetros por vigencia anual y fuente oficial. Se activa al tocar nómina o retención.
---
# Reglas de Nómina y Retención - Colombia

## Aportes del empleado (deducidos del salario)

| Concepto | Porcentaje | Base | Nota |
|----------|------------|------|------|
| Salud | 4% | IBC (Ingreso Base Cotización) | Obligatorio |
| Pensión | 4% | IBC | Obligatorio |
| Fondo Solidaridad Pensional | 1% - 2% | IBC | Solo si IBC > 4 SMLMV (1%), > 16 SMLMV (2%) |
| **Total empleado** | **9% - 10%** | | |

## Aportes del empleador (NO afectan neto del empleado)

| Concepto | Porcentaje | Base |
|----------|------------|------|
| Salud | 8.5% | IBC |
| Pensión | 12% | IBC |
| Riesgos Laborales (ARL) | 0.522% - 6.96% | IBC (según clase de riesgo) |
| Caja Compensación | 4% | IBC |
| ICBF | 3% | IBC |
| SENA | 2% | IBC |
| **Total empleador** | ~30% | |

## Retención en la fuente (DIAN) - Tabla en UVT

**UVT 2025**: $47,065 COP (fuente: DIAN Resolución 000162 de 2024)
**UVT 2024**: $42,412 COP
**UVT 2023**: $38,004 COP

Tabla DIAN 2025 (valores en UVT, aplicar UVT del año correspondiente):

| UVT base | UVT tope | % | UVT a restar |
|----------|----------|---|--------------|
| 0 | 1,090 | 0% | 0 |
| 1,090 | 1,700 | 19% | 207 |
| 1,700 | 4,100 | 28% | 360 |
| 4,100 | 8,670 | 33% | 565 |
| 8,670 | 18,970 | 35% | 738 |
| 18,970 | 31,000 | 37% | 1,116 |
| 31,000 | ∞ | 39% | 1,737 |

**Fórmula**: `retención = (UVT_gravable - UVT_base) * % + UVT_a_restar` → resultado en UVT → multiplicar por UVT del año → redondear a entero COP.

## Parámetros por vigencia anual (tabla `annual_parameters`)

```sql
CREATE TABLE annual_parameters (
    year INTEGER PRIMARY KEY,
    smlmv INTEGER NOT NULL,           -- Salario Mínimo Legal Mensual Vigente
    auxilio_transporte INTEGER NOT NULL, -- Subsidio de transporte
    uvt_value INTEGER NOT NULL,       -- Valor UVT en COP
    valid_from DATE NOT NULL,         -- 2025-01-01
    valid_to DATE NOT NULL,           -- 2025-12-31
    source_url TEXT NOT NULL,         -- URL oficial (DIAN, MinTrabajo)
    created_at TIMESTAMP DEFAULT NOW()
);
```

**Valores 2025 (oficiales)**:
- SMLMV: $1,300,000 COP (Decreto 1572 de 2024)
- Auxilio transporte: $162,000 COP (Decreto 1572 de 2024)
- UVT: $47,065 COP (DIAN Res. 000162/2024)

**Valores 2024 (referencia)**:
- SMLMV: $1,160,000 COP
- Auxilio transporte: $140,606 COP
- UVT: $42,412 COP

## Cálculo de nómina (función pura)

```python
# app/domain/payroll/calculator.py
from decimal import Decimal
from dataclasses import dataclass

@dataclass(frozen=True)
class PayrollParams:
    year: int
    smlmv: int
    auxilio_transporte: int
    uvt_value: int

@dataclass(frozen=True)
class PayrollInput:
    basic_salary: int           # Salario básico mensual
    days_worked: int            # Días laborados (30 max)
    transport_subsidy: bool     # ¿Aplica auxilio transporte? (salario ≤ 2 SMLMV)
    overtime_hours: int = 0
    overtime_type: str = "diurna"  # diurna, nocturna, dominical, festiva

@dataclass(frozen=True)
class PayrollResult:
    gross: int                  # Devengado total
    health: int                 # Salud 4%
    pension: int                # Pensión 4%
    solidarity: int             # Fondo solidaridad 1-2%
    taxable_income: int         # Base gravable para retención
    retention: int              # Retención DIAN
    net: int                    # Neto a pagar
    transport_aid: int          # Auxilio transporte (no gravable)

def calculate_payroll(input: PayrollInput, params: PayrollParams) -> PayrollResult:
    # 1. Salario proporcional
    daily = input.basic_salary / 30
    basic_proportional = int(daily * input.days_worked)
    
    # 2. Auxilio transporte (si aplica y salario ≤ 2 SMLMV)
    transport = params.auxilio_transporte if input.transport_subsidy else 0
    transport_proportional = int(transport * input.days_worked / 30) if transport else 0
    
    # 3. Horas extra (simplificado)
    overtime_value = 0  # Implementar según tipo
    
    # 4. Devengado (gravable + no gravable)
    gross = basic_proportional + transport_proportional + overtime_value
    taxable = basic_proportional + overtime_value  # Auxilio no es gravable
    
    # 5. Aportes empleado (sobre IBC = taxable)
    ibc = taxable
    health = int(ibc * Decimal('0.04'))
    pension = int(ibc * Decimal('0.04'))
    solidarity = 0
    if ibc > 4 * params.smlmv:
        solidarity = int(ibc * Decimal('0.01'))
    if ibc > 16 * params.smlmv:
        solidarity = int(ibc * Decimal('0.02'))
    
    # 6. Base para retención (devengado gravable - aportes)
    retention_base = taxable - health - pension - solidarity
    
    # 7. Retención DIAN (usar tabla UVT del año)
    retention = calculate_retention_dian(retention_base, params.uvt_value, params.year)
    
    # 8. Neto
    net = gross - health - pension - solidarity - retention
    
    return PayrollResult(
        gross=gross,
        health=health,
        pension=pension,
        solidarity=solidarity,
        taxable_income=taxable,
        retention=retention,
        net=net,
        transport_aid=transport_proportional
    )
```

## Pruebas de propiedades

- Neto ≤ Bruto siempre.
- Retención = 0 si base < UVT * 1090 (primer tramo).
- Auxilio transporte solo si salario ≤ 2 SMLMV.
- Solidaridad 1% si IBC > 4 SMLMV, 2% si > 16 SMLMV.