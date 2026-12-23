# ADR 002: Money Representation as Integer (COP) or Decimal

**Status:** Accepted  
**Date:** 2026-12-22  
**Author:** Architect Agent  
**Reviewers:** Domain Finance Validator, Security Reviewer, Code Reviewer

---

## Context

Financial applications are notoriously prone to floating-point errors. The spec explicitly states:

> **Dinero en `REAL`:** el esquema del brief usa `REAL` (coma flotante) para montos. Usa enteros en pesos (COP no usa centavos en la práctica) o `NUMERIC` con `Decimal`. Es el error más común y más caro en apps financieras.

Key constraints from the spec:
- **Money representation**: Integers in COP (no centavos in practice) or `Decimal` — never `float` or `REAL` in DB
- **All financial calculations** in `utils/financial_calc.py` use pure functions
- **Constants by year**: SMLMV, auxilio transporte, UVT stored in DB table with validity period — never hardcoded
- **Davibank rates**: Cuota manejo, seguro, tasa M.V. from real statements — stored as editable parameters, validated against ≥3 real statements
- **Code quality**: Hypothesis property tests for financial math (amortization ends at zero, EA↔MV↔EA stable, net never exceeds gross)

Colombia-specific context:
- COP (Colombian Peso) does not use centavos in everyday transactions; smallest unit is 1 peso
- Legal constants (SMLMV, UVT) are published annually by the government
- Financial regulations require exact calculations for payroll, withholding, and interest

---

## Decision

### Primary Representation: Integer (COP cents-equivalent)

| Aspect | Decision |
|--------|----------|
| **Internal representation** | `int` — whole pesos (COP). 1 unit = 1 COP. |
| **Database column type** | `BIGINT` (PostgreSQL) / `INTEGER` (SQLite) — never `REAL`, `FLOAT`, `DOUBLE PRECISION`, or `NUMERIC` without scale |
| **Pydantic models** | `int` with `ge=0` validation; `PositiveInt` for amounts > 0 |
| **API serialization** | JSON integer (no decimal point) |
| **Frontend (TypeScript)** | `number` (safe up to 2^53 ≈ 9×10^15; COP amounts well within range) or `bigint` for future-proofing |
| **Display formatting** | `new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 0 })` |

### Secondary Representation: `Decimal` (for rates, ratios, intermediate calculations)

| Aspect | Decision |
|--------|----------|
| **When used** | Interest rates (EA, MV, daily), UVT calculations, installment calculations, tax withholding percentages |
| **Python type** | `decimal.Decimal` with `getcontext().prec = 28` (default) |
| **Database column type** | `NUMERIC(precision, scale)` — e.g., `NUMERIC(10, 6)` for rates |
| **Pydantic models** | `Decimal` with `max_digits` / `decimal_places` constraints |
| **Quantization** | Explicit `quantize()` with `ROUND_HALF_UP` for financial rounding (per Colombian regulations) |

### Conversion Rules

| From → To | Rule |
|-----------|------|
| `int` (COP) → `Decimal` | `Decimal(amount)` — exact, no precision loss |
| `Decimal` → `int` (COP) | `(amount * 1).quantize(Decimal('1'), rounding=ROUND_HALF_UP)` then `int()` — only when result is whole pesos |
| Rate × Principal | Compute in `Decimal`, quantize to nearest COP, convert to `int` |
| Division (e.g., installment) | `Decimal` division → `quantize(Decimal('1'), ROUND_HALF_UP)` → `int` |

### Forbidden Patterns

```python
# ❌ NEVER
amount: float
amount: REAL  # in SQL
price * 1.19  # float literal
Decimal(str(float_value))  # float → string → Decimal (lossy)

# ✅ ALWAYS
amount: int  # COP
amount: Decimal  # rates, ratios
Decimal('1.19')  # string literal for Decimal
Decimal(amount)  # int → Decimal (exact)
```

---

## Implementation in `core/financial_calc.py`

All financial calculations are **pure functions** with zero external dependencies:

```python
# core/financial_calc.py
from decimal import Decimal, ROUND_HALF_UP

def calculate_installment(principal: int, n_installments: int, monthly_rate: Decimal) -> int:
    """Calculate fixed installment amount (French amortization). Returns COP integer."""
    if n_installments == 1:
        return principal
    r = monthly_rate
    numerator = Decimal(principal) * r * (1 + r) ** n_installments
    denominator = (1 + r) ** n_installments - 1
    return int((numerator / denominator).quantize(Decimal('1'), rounding=ROUND_HALF_UP))

def ea_to_mv(ea: Decimal) -> Decimal:
    """Effective Annual → Monthly Effective. Pure function."""
    return (1 + ea) ** (Decimal(1) / 12) - 1

def mv_to_daily(mv: Decimal, days_in_month: int = 30) -> Decimal:
    """Monthly Effective → Daily. Pure function."""
    return (1 + mv) ** (Decimal(1) / days_in_month) - 1

def calculate_withholding(gross: int, uvt_value: int, brackets: list[tuple[Decimal, Decimal]]) -> int:
    """Calculate retención en la fuente per DIAN UVT brackets. Returns COP integer."""
    # ... pure implementation using Decimal for UVT math, returns int COP
```

### Database Schema (Alembic)

```python
# migrations/versions/xxx_initial.py
from alembic import op
import sqlalchemy as sa

def upgrade():
    op.create_table(
        'transactions',
        sa.Column('id', sa.BigInteger, primary_key=True),
        sa.Column('user_id', sa.BigInteger, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('amount_cop', sa.BigInteger, nullable=False),  # INTEGER COP
        sa.Column('installments', sa.Integer, nullable=False, default=1),
        # ...
    )
    
    op.create_table(
        'davibank_rates',
        sa.Column('id', sa.BigInteger, primary_key=True),
        sa.Column('cuota_manejo_cop', sa.BigInteger, nullable=False),  # INTEGER COP
        sa.Column('seguro_rate', sa.Numeric(10, 6), nullable=False),   # DECIMAL rate
        sa.Column('tasa_mv', sa.Numeric(10, 6), nullable=False),       # DECIMAL rate
        sa.Column('valid_from', sa.Date, nullable=False),
        sa.Column('valid_to', sa.Date, nullable=True),
        # ...
    )
    
    op.create_table(
        'annual_constants',
        sa.Column('id', sa.BigInteger, primary_key=True),
        sa.Column('year', sa.Integer, nullable=False, unique=True),
        sa.Column('smlmv_cop', sa.BigInteger, nullable=False),        # INTEGER COP
        sa.Column('auxilio_transporte_cop', sa.BigInteger, nullable=False),
        sa.Column('uvt_cop', sa.BigInteger, nullable=False),          # INTEGER COP (UVT value in pesos)
        # ...
    )
```

### Property-Based Tests (Hypothesis)

```python
# tests/test_financial_calc_properties.py
from hypothesis import given, strategies as st
from core.financial_calc import calculate_installment, ea_to_mv, mv_to_ea

@given(
    principal=st.integers(min_value=1, max_value=100_000_000),
    n=st.integers(min_value=1, max_value=60),
    ea=st.decimals(min_value='0.01', max_value='0.50', places=4)
)
def test_amortization_ends_at_zero(principal, n, ea):
    mv = ea_to_mv(ea)
    installment = calculate_installment(principal, n, mv)
    # Simulate amortization schedule
    balance = Decimal(principal)
    for _ in range(n):
        interest = (balance * mv).quantize(Decimal('1'), ROUND_HALF_UP)
        principal_paid = installment - interest
        balance -= principal_paid
    assert balance == 0  # Property: amortization ends exactly at zero

@given(ea=st.decimals(min_value='0.001', max_value='1.0', places=6))
def test_ea_mv_roundtrip_stable(ea):
    mv = ea_to_mv(ea)
    ea_back = mv_to_ea(mv)
    # Property: EA → MV → EA is stable within precision
    assert abs(ea - ea_back) < Decimal('0.000001')
```

---

## Consequences

### Positive
- **Zero floating-point errors**: Integer arithmetic is exact; `Decimal` for rates with explicit rounding
- **Regulatory compliance**: Colombian financial calculations require exact rounding (ROUND_HALF_UP)
- **Testability**: Pure functions + Hypothesis = exhaustive property verification
- **Database integrity**: `BIGINT` for amounts prevents schema-level float insertion
- **Performance**: Integer ops faster than `Decimal`; `Decimal` only where needed (rates)
- **Auditability**: Every COP amount is an exact integer; no "0.0000001" drift

### Negative / Trade-offs
- **Two types for money**: `int` for amounts, `Decimal` for rates — developers must know which to use
- **Display formatting**: Frontend must format `int` as currency (handled by `Intl.NumberFormat`)
- **Migration from float**: Not applicable (greenfield), but schema enforces `BIGINT`/`NUMERIC`
- **Large numbers**: COP values can reach billions (e.g., mortgage); `BIGINT` handles up to 9×10^18

### Risks & Mitigations
| Risk | Mitigation |
|------|------------|
| Developer uses `float` by mistake | Ruff rule: forbid `float` in financial modules; mypy strict; code review checklist |
| Incorrect quantization | Centralized `quantize_cop()` helper; unit tests for edge cases (0.5 rounding) |
| Rate precision loss | `Decimal` with 28-digit precision; `NUMERIC(10,6)` in DB (6 decimal places = 0.0001%) |
| Frontend `number` precision limit | COP max realistic ~10^12 (1 trillion); JS `number` safe to 9×10^15; use `bigint` if needed |

---

## Related ADRs
- ADR 001: Technology Stack Selection
- ADR 003: Authentication Strategy
- ADR 004: Email Ingestion Pipeline

---

## References
- Spec: "Global Constraints > Money representation" (line 19)
- Spec: "Correcciones al brief v2 > Dinero en REAL" (line 25)
- Spec: "Skills > financial-math-cop" (line 72)
- Colombian DIAN UVT methodology
- IEEE 754 / Python `decimal` module documentation