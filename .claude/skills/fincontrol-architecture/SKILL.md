---
name: fincontrol-architecture
description: Capas, reglas de dependencia, patrón Protocol + repositorio, estructura de carpetas de FinControl. Se activa al crear o mover código entre capas.
---
# Arquitectura de FinControl

## Capas y reglas de dependencia

```
api → services → repositories (Protocol) → models
           ↑
    domain (core/financial_calc.py, payroll, debt)
```

**Regla de oro**: El dominio **nunca** importa de `api` ni `infrastructure`. Verificado por `import-linter` en CI.

## Estructura de carpetas (backend/app/)

```
app/
├── api/                    # Routers FastAPI, serialización, validación Pydantic
│   ├── v1/
│   │   ├── endpoints/      # Un archivo por recurso
│   │   └── dependencies.py # Auth, DB session, pagination
│   └── main.py             # App factory, middleware, exception handlers
├── services/               # Casos de uso, orquestación, lógica de aplicación
│   ├── auth_service.py
│   ├── transaction_service.py
│   ├── budget_service.py
│   └── payroll_service.py
├── domain/                 # Lógica de negocio PURA, cero dependencias externas
│   ├── models/             # Entidades de dominio (dataclasses/Pydantic)
│   ├── repositories/       # Protocolos (interfaces) de repositorio
│   ├── payroll/            # Reglas de nómina por vigencia
│   ├── debt/               # Avalancha, amortización
│   └── budget/             # Reglas de presupuesto/alertas
├── core/                   # Utilidades puras compartidas
│   ├── financial_calc.py   # Funciones puras: EA↔MV, amortización, redondeo
│   ├── security.py         # Argon2id, JWT (PyJWT)
│   └── config.py           # Settings (pydantic-settings)
├── infrastructure/         # Implementaciones concretas
│   ├── repositories/       # SQLAlchemy impl de Protocolos
│   ├── database/           # Engine, session, base
│   ├── email/              # Gmail client, parsers, LLM fallback
│   └── migrations/         # Alembic env + scripts
└── integrations/           # Clientes externos (Gmail API, etc.)
    └── davibank/
        └── parsers/        # v1/, v2/... parsers versionados
```

## Patrón Repository con Protocol

```python
# app/domain/repositories/transaction_repo.py
from typing import Protocol, Sequence
from app.domain.models.transaction import Transaction

class TransactionRepository(Protocol):
    async def get_by_id(self, id: int) -> Transaction | None: ...
    async def list_by_user(self, user_id: int, *, limit: int, offset: int) -> Sequence[Transaction]: ...
    async def add(self, transaction: Transaction) -> Transaction: ...
    async def delete(self, id: int) -> None: ...

# app/infrastructure/repositories/sql_transaction_repo.py
from app.domain.repositories.transaction_repo import TransactionRepository
from app.domain.models.transaction import Transaction
from app.infrastructure.database import AsyncSession

class SqlTransactionRepository:
    def __init__(self, session: AsyncSession): ...
    # Implementación con SQLAlchemy 2.0 async
```

## Convenciones

- **Dinero**: `int` (COP) o `Decimal` — nunca `float`. `financial_calc.py` usa `Decimal`.
- **Constantes por año**: SMLMV, UVT, auxilio transporte, tasas Davibank → tablas `annual_parameters` con `valid_from`/`valid_to`.
- **Auth**: Argon2id (`argon2-cffi`), JWT rotativo (`PyJWT`), access 15min, refresh 30d.
- **Email**: Gmail `readonly`, SPF/DKIM/DMARC `pass` obligatorio, parsers deterministas primero.
- **LLM**: Temp 0, JSON estructurado, máx 300 tokens, sin herramientas, correo como DATO.