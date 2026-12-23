---
name: test-standards
description: Pirámide, Hypothesis para cálculos, casos dorados, cobertura mínima por módulo. Se activa al escribir pruebas.
---
# Estándares de Pruebas - FinControl

## Pirámide de pruebas

```
        E2E (Playwright)           ← Pocos, flujos críticos
       /            \
   Integración       Integración   ← Medios, API + DB real
  /        \        /       \
Unitarias  Unitarias  Unitarias   ← Muchos, funciones puras, servicios
```

## Cobertura mínima

| Módulo | Cobertura | Medida |
|--------|-----------|--------|
| **Global** | **80%** | `pytest --cov --cov-fail-under=80` |
| `app/core/financial_calc.py` | **95%** | Cálculos financieros |
| `app/domain/payroll/` | **95%** | Reglas nómina/retención |
| `app/domain/debt/` | **90%** | Avalancha, amortización |
| Parsers email | **100% fixtures** | Casos dorados |
| Resto | 80% | |

## TDD Obligatorio

1. **RED**: Escribir prueba que falla → confirmar que falla por razón correcta.
2. **GREEN**: Implementar mínimo para pasar.
3. **REFACTOR**: Limpiar manteniendo verde.
4. **REGRESIÓN**: Cada bug → prueba que lo captura antes de fix.

## Nomenclatura

```
test_<qué>_<cuándo>_<esperado>

Ejemplos:
test_calculate_installment_positive_rate_returns_positive_installment
test_payroll_retention_base_below_threshold_returns_zero
test_davibank_parser_v1_standard_purchase_extracts_all_fields
test_transaction_service_create_duplicate_idempotent_returns_existing
```

## Estructura de directorios

```
tests/
├── unit/
│   ├── core/
│   │   └── test_financial_calc.py
│   ├── domain/
│   │   ├── payroll/
│   │   │   └── test_calculator.py
│   │   └── debt/
│   │       └── test_avalanche.py
│   └── services/
│       └── test_transaction_service.py
├── integration/
│   ├── api/
│   │   └── test_transactions_endpoints.py
│   └── repositories/
│       └── test_sql_transaction_repo.py
├── e2e/
│   └── test_critical_flows.py
├── fixtures/
│   ├── davibank/
│   │   ├── v1_purchase_standard_01.html
│   │   └── v1_purchase_installments_01.html
│   └── payroll/
│       └── sample_parameters.json
├── conftest.py          # Fixtures compartidos (DB, client, auth)
└── test_financial_calc_properties.py  # Hypothesis
```

## Fixtures compartidos (`conftest.py`)

```python
# tests/conftest.py
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import StaticPool

from app.main import app
from app.infrastructure.database import get_session, Base

@pytest.fixture(scope="session")
def engine():
    # SQLite en memoria para tests
    return create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

@pytest.fixture(scope="function")
async def session(engine):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSession(engine) as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.fixture
def client(session):
    def override_get_session():
        yield session
    app.dependency_overrides[get_session] = override_get_session
    yield AsyncClient(app=app, base_url="http://test")
    app.dependency_overrides.clear()
```

## Hypothesis - Propiedades financieras

```python
# tests/test_financial_calc_properties.py
from hypothesis import given, settings, strategies as st
from decimal import Decimal
import pytest

from app.core.financial_calc import (
    ea_to_mv, mv_to_ea, calcular_cuota_fija, tabla_amortizacion
)

@settings(max_examples=200, deadline=None)
@given(
    ea=st.decimals(min_value='0', max_value='1', places=6),
    n=st.integers(1, 360)
)
def test_ea_mv_roundtrip_stability(ea: Decimal, n: int):
    """EA → MV → EA debe ser estable (diferencia < 0.0001%)."""
    mv = ea_to_mv(ea)
    ea_back = mv_to_ea(mv)
    diff = abs(ea - ea_back) / ea if ea > 0 else Decimal(0)
    assert diff < Decimal('0.000001')

@settings(max_examples=100)
@given(
    principal=st.integers(1000, 1_000_000_000),
    mv=st.decimals(min_value='0', max_value='0.05', places=6),
    n=st.integers(1, 360)
)
def test_amortization_ends_at_zero(principal: int, mv: Decimal, n: int):
    """La amortización siempre termina en saldo cero."""
    tabla = tabla_amortizacion(principal, mv, n)
    assert tabla[-1]["saldo"] == 0

@settings(max_examples=100)
@given(
    principal=st.integers(1000, 1_000_000_000),
    mv=st.decimals(min_value='0', max_value='0.05', places=6),
    n=st.integers(1, 360)
)
def test_total_capital_equals_principal(principal: int, mv: Decimal, n: int):
    """Suma de capital = principal original."""
    tabla = tabla_amortizacion(principal, mv, n)
    assert sum(row["capital"] for row in tabla) == principal

@settings(max_examples=100)
@given(
    principal=st.integers(1000, 1_000_000_000),
    mv=st.decimals(min_value='0', max_value='0.05', places=6),
    n=st.integers(1, 360)
)
def test_installment_constant(principal: int, mv: Decimal, n: int):
    """Cuota fija en todas las filas (francés)."""
    tabla = tabla_amortizacion(principal, mv, n)
    assert all(row["cuota"] == tabla[0]["cuota"] for row in tabla)

@settings(max_examples=100)
@given(
    principal=st.integers(1000, 1_000_000_000),
    mv=st.decimals(min_value='0', max_value='0.05', places=6),
    n=st.integers(1, 360)
)
def test_net_never_exceeds_gross(principal: int, mv: Decimal, n: int):
    """Total pagado ≥ principal (interés ≥ 0)."""
    tabla = tabla_amortizacion(principal, mv, n)
    total = sum(row["cuota"] for row in tabla)
    assert total >= principal
```

## Casos dorados (parsers email)

```python
# tests/integration/email/test_davibank_parser.py
import pytest
from pathlib import Path

from app.integrations.davibank.parsers.factory import get_parser

FIXTURES_DIR = Path(__file__).parent.parent.parent / "fixtures" / "davibank"

@pytest.mark.parametrize("fixture_file", sorted(FIXTURES_DIR.glob("*.html")))
def test_davibank_parser_golden_cases(fixture_file):
    html = fixture_file.read_text(encoding="utf-8")
    
    # Probar todos los parsers hasta que uno funcione
    parsed = False
    for version in [1, 2]:  # Agregar versiones nuevas
        parser = get_parser(version)
        if parser.can_parse(html):
            result = parser.parse(html, gmail_message_id=f"test-{fixture_file.stem}")
            # Validaciones básicas
            assert result.monto_cop > 0
            assert result.comercio and len(result.comercio) >= 2
            assert result.fecha_hora is not None
            parsed = True
            break
    
    assert parsed, f"Ningún parser pudo procesar {fixture_file.name}"
```

## Datos de prueba

- **NUNCA** datos reales de correo, usuarios, tarjetas.
- **Siempre** sintéticos o anonimizados (fixtures).
- Generadores de datos: `factory_boy` o `hypothesis` para domain models.

## Ejecución

```bash
# Todos los tests con cobertura
cd backend && pytest --cov --cov-fail-under=80 -v

# Solo unitarias (rápido)
cd backend && pytest tests/unit -v

# Solo propiedades (Hypothesis)
cd backend && pytest tests/test_financial_calc_properties.py -v

# Con reporte HTML
cd backend && pytest --cov --cov-report=html
```