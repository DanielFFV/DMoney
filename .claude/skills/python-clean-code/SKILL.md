---
name: python-clean-code
description: Configuración de ruff, mypy y límites de complejidad, convenciones de nombres y errores. Se activa al escribir o revisar código Python.
---
# Clean Code Python - FinControl

## Herramientas y configuración (ver `backend/pyproject.toml`)

### Ruff (lint + format)
```toml
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "N", "UP", "B", "S", "C90", "SIM", "RUF", "ANN", "DTZ", "T20"]

[tool.ruff.lint.mccabe]
max-complexity = 10

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["S101", "ANN"]  # assert en tests, sin type hints en fixtures
```

**Reglas clave**:
- `E/F`: pyflakes (errores sintaxis, imports)
- `I`: isort (imports ordenados)
- `N`: pep8-naming (convenciones)
- `UP`: pyupgrade (Python 3.12+ syntax)
- `B`: bugbear (bugs comunes)
- `S`: bandit (seguridad)
- `C90`: mccabe (complejidad ≤10)
- `SIM`: simplify (simplificaciones)
- `RUF`: ruff-specific
- `ANN`: type hints (flake8-annotations)
- `DTZ`: datetime tz-aware
- `T20`: flake8-print (no prints en prod)

### Mypy (tipado estricto)
```toml
[tool.mypy]
strict = true
plugins = ["pydantic.mypy"]
```

### Import-linter (arquitectura)
```toml
[tool.importlinter]
root_package = "app"

[[tool.importlinter.contracts]]
name = "El dominio no depende de la infraestructura"
type = "forbidden"
source_modules = ["app.domain"]
forbidden_modules = ["app.api", "app.infrastructure"]
```

## Convenciones de nombres

| Tipo | Convención | Ejemplo |
|------|------------|---------|
| Módulos | `snake_case` | `financial_calc.py` |
| Clases | `PascalCase` | `TransactionRepository` |
| Funciones/métodos | `snake_case` | `calculate_installment` |
| Constantes | `UPPER_SNAKE_CASE` | `MAX_INSTALLMENTS = 60` |
| Variables | `snake_case` | `user_id`, `monthly_budget` |
| Booleanos | `is_`/`has_`/`can_`/`should_` | `is_active`, `has_permission` |
| Tipos genéricos | `T`, `T_co`, `T_contra` | `Repository[T]` |
| Protocolos | `*Repository`, `*Service` | `TransactionRepository` |
| Implementaciones | `Sql*`, `InMemory*` | `SqlTransactionRepository` |

## Estructura de código

### Funciones puras (dominio)
```python
# app/core/financial_calc.py
from decimal import Decimal, ROUND_HALF_EVEN

def ea_to_mv(ea: Decimal) -> Decimal:
    """Convierte tasa efectiva anual a mensual vencida."""
    if ea < 0:
        raise ValueError("EA no puede ser negativa")
    return (Decimal(1) + ea) ** (Decimal(1) / Decimal(12)) - Decimal(1)
```
- Sin efectos secundarios, sin I/O, deterministas.
- Validación de precondiciones al inicio.
- Docstring en formato Google/NumPy.

### Clases de servicio (casos de uso)
```python
# app/services/transaction_service.py
from app.domain.repositories.transaction_repo import TransactionRepository
from app.domain.models.transaction import Transaction

class TransactionService:
    def __init__(self, repo: TransactionRepository):
        self._repo = repo
    
    async def create_transaction(self, user_id: int, data: TransactionCreate) -> Transaction:
        # Validación de negocio
        if data.amount <= 0:
            raise ValueError("Monto debe ser positivo")
        # Delegar a repo
        transaction = Transaction(user_id=user_id, **data.model_dump())
        return await self._repo.add(transaction)
```
- Inyección de dependencias (Protocol).
- Un caso de uso por método público.
- Excepciones de dominio, no HTTP.

### Routers (API)
```python
# app/api/v1/endpoints/transactions.py
from fastapi import APIRouter, Depends, status
from app.api.dependencies import get_current_user, get_transaction_service
from app.services.transaction_service import TransactionService
from app.schemas.transaction import TransactionCreate, TransactionRead

router = APIRouter(prefix="/transactions", tags=["transactions"])

@router.post("", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    data: TransactionCreate,
    service: TransactionService = Depends(get_transaction_service),
    current_user: User = Depends(get_current_user),
):
    return await service.create_transaction(current_user.id, data)
```
- Solo serialización, validación Pydantic, delegación a servicio.
- Sin lógica de negocio.

## Manejo de errores

### Excepciones de dominio
```python
# app/core/exceptions.py
class DomainError(Exception):
    """Error de regla de negocio."""
    pass

class InsufficientFundsError(DomainError):
    pass

class InvalidTransactionError(DomainError):
    pass
```

### Mapeo a HTTP (en `api/main.py`)
```python
from fastapi import Request, FastAPI
from fastapi.responses import JSONResponse
from app.core.exceptions import DomainError

@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    return JSONResponse(
        status_code=400,
        content={"error": "domain_error", "message": str(exc)},
    )
```

## Type hints obligatorios

- **Todos** los parámetros y retornos de funciones públicas.
- `from __future__ import annotations` (Python 3.12+ default).
- `typing` imports: `Sequence`, `Mapping`, `Optional`, `Union`, `Annotated`.
- Pydantic v2: `Field`, `field_validator`, `model_validator`.

## Complejidad

- **McCabe ≤ 10** por función (ruff C901).
- Si supera: extraer a función privada o nueva clase.
- `ruff check .` falla si hay violaciones.

## Imports

```python
# 1. Stdlib
from datetime import datetime
from decimal import Decimal
from typing import Protocol

# 2. Third-party
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

# 3. Local (relativos dentro del package)
from app.domain.models.transaction import Transaction
from app.domain.repositories.transaction_repo import TransactionRepository
```

## Tests (ver skill `test-standards`)

- Nombres: `test_<que>_<cuando>_<esperado>`
- Fixtures en `tests/fixtures/`.
- Hypothesis para propiedades matemáticas.