# FinControl

Plataforma de finanzas personales con FastAPI (backend) + React (frontend).

## Arquitectura

- **Backend**: FastAPI + SQLAlchemy 2.0 + Alembic + Pydantic v2
- **Frontend**: React 18 + TypeScript + Vite + TanStack Query + Zod
- **Base de datos**: SQLite (dev) / PostgreSQL (prod)
- **Autenticación**: Argon2id + JWT rotativo (PyJWT)
- **Dinero**: Enteros en COP o `Decimal` — nunca `float`

## Requisitos

- Python 3.12+
- Node.js 22+
- Docker (opcional)

## Inicio rápido

### Con Docker (recomendado)

```bash
# Copiar variables de entorno
cp backend/.env.example backend/.env
# Editar backend/.env con tus valores

# Levantar servicios
docker-compose up -d

# API disponible en http://localhost:8000
# Frontend en http://localhost:5173
# Docs API en http://localhost:8000/docs
```

### Desarrollo local

```bash
# Backend
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env
# Editar .env
alembic upgrade head
uvicorn app.api.main:app --reload

# Frontend (en otra terminal)
cd frontend
npm install
npm run dev
```

## Comandos de calidad (Backend)

```bash
cd backend

# Lint + format
ruff check . && ruff format --check .

# Tipos
mypy --strict .

# Import linter (arquitectura)
lint-imports

# Tests con cobertura
pytest --cov --cov-fail-under=80

# Todo junto
ruff check . && ruff format --check . && mypy --strict . && lint-imports && pytest --cov --cov-fail-under=80
```

## Comandos de calidad (Frontend)

```bash
cd frontend

# Lint + tipos + tests
npm run lint && npx tsc --noEmit && npm test
```

## Estructura del proyecto

```
fincontrol-agentic/
├── backend/
│   ├── app/
│   │   ├── api/           # Routers FastAPI
│   │   ├── services/      # Casos de uso
│   │   ├── domain/        # Lógica de negocio PURA
│   │   │   ├── models/    # Entidades de dominio
│   │   │   └── repositories/  # Protocolos (interfaces)
│   │   ├── core/          # Utilidades puras (financial_calc, security, config)
│   │   ├── infrastructure/    # Implementaciones concretas
│   │   │   ├── database/  # SQLAlchemy, modelos DB
│   │   │   └── repositories/  # Repositorios SQL
│   │   └── integrations/  # Clientes externos (Gmail, Davibank parsers)
│   ├── tests/             # Tests (unit, integration, e2e)
│   ├── pyproject.toml     # Configuración de calidad
│   ├── requirements.txt   # Dependencias para pip-audit
│   ├── alembic.ini        # Configuración migraciones
│   └── CLAUDE.md          # Reglas para agentes
├── frontend/
│   ├── src/
│   │   ├── pages/         # Páginas routadas
│   │   ├── components/    # UI reutilizable
│   │   ├── hooks/         # Lógica + TanStack Query
│   │   ├── schemas/       # Zod schemas
│   │   └── api/           # Cliente tipado
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
├── .claude/
│   ├── agents/            # 11 agentes especializados
│   └── skills/            # 9 skills del proyecto
├── .github/workflows/ci.yml  # Pipeline CI completo
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Agentes y Skills

Ver `.claude/agents/` y `.claude/skills/`.

Agentes: architect, security-reviewer, domain-finance-validator, test-engineer, backend-dev, email-ingestion-dev, frontend-dev, code-reviewer, devops, docs-writer, eval-engineer.

Skills: fincontrol-architecture, financial-math-cop, colombia-payroll-rules, davibank-email-formats, email-llm-extraction, security-baseline, python-clean-code, test-standards, db-migrations.

## CI/CD

Pipeline en `.github/workflows/ci.yml` con jobs:
- **backend**: ruff, mypy, lint-imports, pytest + coverage
- **security**: gitleaks, bandit, semgrep, pip-audit
- **frontend**: ESLint, tsc --strict, vitest, npm audit
- **container**: Trivy scan (HIGH, CRITICAL)

## Licencia

Proyecto personal.