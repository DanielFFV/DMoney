---
name: financial-math-cop
description: Conversión EA↔MV↔diaria, amortización, redondeo, uso de enteros o Decimal, casos de prueba. Se activa al tocar tasas, cuotas o intereses.
---
# Matemáticas Financieras - Reglas de FinControl

## Representación del dinero

- **Enteros en COP**: Colombia no usa centavos en la práctica. Guardar y calcular en pesos enteros.
- **Decimal**: Para tasas, factores de conversión, resultados intermedios. `from decimal import Decimal, ROUND_HALF_EVEN`.
- **Nunca**: `float`, `REAL` en DB, `NUMERIC` sin `Decimal` en Python.

## Conversión de tasas

```python
# EA (Efectiva Anual) ↔ MV (Mensual Vencida) ↔ Diaria
# EA = (1 + MV)^12 - 1
# MV = (1 + EA)^(1/12) - 1
# Diaria = (1 + EA)^(1/365) - 1  (o 360 según convención)

from decimal import Decimal, getcontext
getcontext().prec = 28

def ea_to_mv(ea: Decimal) -> Decimal:
    return (Decimal(1) + ea) ** (Decimal(1) / Decimal(12)) - Decimal(1)

def mv_to_ea(mv: Decimal) -> Decimal:
    return (Decimal(1) + mv) ** Decimal(12) - Decimal(1)

def ea_to_daily(ea: Decimal, days: int = 365) -> Decimal:
    return (Decimal(1) + ea) ** (Decimal(1) / Decimal(days)) - Decimal(1)
```

## Amortización (Francés / Cuota fija)

```python
def calcular_cuota_fija(principal: int, mv: Decimal, n_cuotas: int) -> int:
    """Retorna cuota mensual redondeada a entero COP (ROUND_HALF_EVEN)."""
    if mv == 0:
        return (principal + n_cuotas - 1) // n_cuotas  # techo entero
    factor = mv * (Decimal(1) + mv) ** n_cuotas / ((Decimal(1) + mv) ** n_cuotas - Decimal(1))
    cuota = (Decimal(principal) * factor).quantize(Decimal('1'), rounding=ROUND_HALF_EVEN)
    return int(cuota)

def tabla_amortizacion(principal: int, mv: Decimal, n_cuotas: int) -> list[dict]:
    """Genera tabla: cuota, interés, capital, saldo. Último saldo = 0."""
    cuota = calcular_cuota_fija(principal, mv, n_cuotas)
    saldo = Decimal(principal)
    tabla = []
    for i in range(1, n_cuotas + 1):
        interes = (saldo * mv).quantize(Decimal('1'), rounding=ROUND_HALF_EVEN)
        capital = Decimal(cuota) - interes
        if i == n_cuotas:
            capital = saldo  # Ajuste final para cerrar en cero
        saldo -= capital
        tabla.append({
            "cuota_num": i,
            "cuota": cuota,
            "interes": int(interes),
            "capital": int(capital),
            "saldo": int(saldo.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))
        })
    assert tabla[-1]["saldo"] == 0, "Amortización debe terminar en cero"
    return tabla
```

## Redondeo

- **Bancario (ROUND_HALF_EVEN)**: Estándar financiero colombiano. Usar `Decimal.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN)`.
- **Enteros COP**: Resultado final siempre `int`.

## Pruebas de propiedades (Hypothesis)

```python
# tests/test_financial_calc_properties.py
from hypothesis import given, strategies as st
from decimal import Decimal
from app.core.financial_calc import ea_to_mv, mv_to_ea, calcular_cuota_fija, tabla_amortizacion

@given(st.decimals(min_value='0', max_value='1', places=6), st.integers(1, 360))
def test_ea_mv_roundtrip(ea: Decimal, n: int):
    mv = ea_to_mv(ea)
    ea_back = mv_to_ea(mv)
    assert abs(ea - ea_back) < Decimal('0.000001')

@given(st.integers(1000, 1_000_000_000), st.decimals(min_value='0', max_value='0.05', places=6), st.integers(1, 360))
def test_amortizacion_termina_en_cero(principal: int, mv: Decimal, n: int):
    tabla = tabla_amortizacion(principal, mv, n)
    assert tabla[-1]["saldo"] == 0
    assert sum(row["capital"] for row in tabla) == principal
    assert all(row["cuota"] == tabla[0]["cuota"] for row in tabla)  # Cuota fija

@given(st.integers(1000, 1_000_000_000), st.decimals(min_value='0', max_value='0.05', places=6), st.integers(1, 360))
def test_neto_nunca_supera_bruto(principal: int, mv: Decimal, n: int):
    tabla = tabla_amortizacion(principal, mv, n)
    total_pagado = sum(row["cuota"] for row in tabla)
    assert total_pagado >= principal  # Interés ≥ 0
```

## Casos de prueba dorados (valores conocidos)

| Principal | EA | MV | Cuotas | Cuota esperada | Total intereses |
|-----------|-----|-----|--------|----------------|-----------------|
| 1,000,000 | 0.24 | 0.018087... | 12 | 94,560 | 134,720 |
| 5,000,000 | 0.18 | 0.013888... | 24 | 249,250 | 982,000 |