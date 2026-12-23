# ADR 001: Technology Stack Selection

**Status:** Accepted  
**Date:** 2026-12-22  
**Author:** Architect Agent  
**Reviewers:** Security Reviewer, Code Reviewer

---

## Context

FinControl is a personal finance platform requiring:
- **Backend**: REST API with strong typing, async support, and robust ecosystem for financial calculations, database migrations, and email integration
- **Frontend**: Modern SPA with type safety, reactive state management, and good developer experience
- **Database**: Relational with ACID guarantees for financial data; SQLite for dev, PostgreSQL for production
- **Authentication**: Industry-standard, well-maintained libraries for password hashing and JWT
- **Email Ingestion**: Gmail API with OAuth 2.0, deterministic parsing first, LLM fallback second
- **CI/CD**: Automated quality gates (lint, type-check, test, security scans)
- **Observability**: Structured logging, correlation IDs, audit trails

Key constraints from the spec:
- Money as integers (COP) or `Decimal` — never `float`
- Constants by year (SMLMV, auxilio transporte, UVT) in DB with validity periods
- Davibank rates as editable parameters validated against ≥3 real statements
- Security libraries: `PyJWT` (not `python-jose`), `argon2-cffi` (not `passlib`)
- Google OAuth in production mode (unverified, single account) to avoid 7-day refresh token expiry
- LLM usage: no arithmetic, only extraction/classification/explanation; temperature 0, structured output, max 300 tokens, no tools; prompt injection defense via DATA marking
- Code quality gates: ruff (zero errors), mypy strict (zero errors), McCabe ≤10, import-linter (domain ↛ infra/API), pytest 80%/95%, Hypothesis for financial math
- Frontend gates: ESLint + `tsc --strict` + Prettier (zero errors, no `any`), Vitest + Testing Library + Playwright

---

## Decision

### Backend
| Component | Choice | Rationale |
|-----------|--------|-----------|
| **Language** | Python 3.12 | Modern async support, excellent financial/math libraries, strong typing via mypy |
| **Framework** | FastAPI | Async-native, automatic OpenAPI docs, Pydantic v2 integration, high performance |
| **ORM** | SQLAlchemy 2.0 (async) | Mature, async support, flexible query building, Alembic integration |
| **Migrations** | Alembic | Version-controlled, reversible, SQLAlchemy-native |
| **Validation** | Pydantic v2 | Fast, strict mode, JSON Schema generation, integrates with FastAPI |
| **Password Hashing** | `argon2-cffi` | Memory-hard, OWASP-recommended, actively maintained (not `passlib`) |
| **JWT** | `PyJWT` | Actively maintained, standard-compliant (not `python-jose`) |
| **Email Client** | Google API Python Client (`google-api-python-client`) | Official Gmail API support, OAuth 2.0 flow |
| **Encryption** | `cryptography` (Fernet) | For token encryption at rest |
| **Async HTTP** | `httpx` | For LLM provider calls, async support |
| **Settings** | `pydantic-settings` | Type-safe config from env vars |
| **Testing** | `pytest` + `pytest-asyncio` + `Hypothesis` | Property-based testing for financial math |
| **Linting/Format** | `ruff` | Fast, comprehensive rules (bugbear, security, simplification, datetime) |
| **Type Checking** | `mypy --strict` | Zero-error policy |
| **Import Linting** | `import-linter` | Enforce layered architecture (domain ↛ infra/API) |
| **Security Scans** | `bandit`, `semgrep`, `pip-audit` | CI-integrated |

### Frontend
| Component | Choice | Rationale |
|-----------|--------|-----------|
| **Framework** | React 18 + TypeScript | Mature, component model, strict typing |
| **Build Tool** | Vite | Fast HMR, optimized builds |
| **State/Data** | TanStack Query (React Query) | Server state management, caching, deduplication |
| **Forms/Validation** | `react-hook-form` + `zod` | Type-safe schemas shared with backend |
| **UI Primitives** | `radix-ui` + `tailwindcss` | Accessible, unstyled primitives; utility-first CSS |
| **Charts** | `recharts` | React-native, declarative |
| **Routing** | `react-router-dom` v6 | Standard, nested routes |
| **Linting** | `eslint` + `typescript-eslint` | Strict rules, no `any` |
| **Formatting** | `prettier` | Consistent style |
| **Type Checking** | `tsc --strict` | Zero-error policy |
| **Unit/Integration Tests** | `vitest` + `@testing-library/react` | Fast, React-native |
| **E2E Tests** | `playwright` | Critical flows: login, installment projection, monthly close |
| **Security Audit** | `npm audit` | CI-integrated |

### Infrastructure
| Component | Choice | Rationale |
|-----------|--------|-----------|
| **Container** | Docker multi-stage | Minimal images, non-root user |
| **Orchestration** | `docker-compose` (dev), manual/simple deploy (prod) | Single-user app, no k8s needed |
| **Database (Dev)** | SQLite | Zero-config, file-based |
| **Database (Prod)** | PostgreSQL | ACID, concurrency, JSONB for flexible metadata |
| **Reverse Proxy** | Nginx (prod) | TLS termination, static files, rate limiting |
| **CI/CD** | GitHub Actions | Native integration, matrix builds, secret management |
| **SBOM** | `syft` / `cyclonedx` | Supply chain transparency |

---

## Consequences

### Positive
- **Strong typing end-to-end**: Python (mypy strict) + TypeScript (tsc strict) + Pydantic/Zod shared schemas
- **Security-first defaults**: Argon2id, PyJWT, encrypted tokens, read-only Gmail scope, LLM guardrails
- **Financial correctness**: Integer/Decimal money, property-based tests, deterministic parsers first
- **Maintainable architecture**: Layered (api → services → repositories → models), import-linter enforced
- **Modern DX**: FastAPI auto-docs, Vite HMR, ruff speed, pytest/Hypothesis
- **Observability built-in**: Structured logs, correlation IDs, audit logs, no PII in logs

### Negative / Trade-offs
- **Python async complexity**: Requires discipline (async/await everywhere, no blocking calls in async context)
- **Two language stacks**: Context switching between Python/TypeScript; shared schemas mitigate
- **LLM vendor lock-in**: Mitigated by kill switch (parser-only mode) and provider-agnostic interface
- **Single-user OAuth**: Google "unverified production" mode has warning screen; acceptable for personal use
- **No k8s**: Manual deploy for prod; acceptable for personal app, documented in runbooks

### Risks & Mitigations
| Risk | Mitigation |
|------|------------|
| SQLAlchemy 2.0 async learning curve | Team training; strict pattern: `async with session.begin()` |
| Pydantic v2 breaking changes | Pin version; test upgrades in CI |
| Tailwind CSS purge issues | Configure `content` paths correctly; test production build |
| Gmail API quota limits | Incremental sync (`history.list`); exponential backoff; monitoring |
| LLM cost overrun | Daily spend cap; kill switch; max 300 tokens; temperature 0 |

---

## Related ADRs
- ADR 002: Money as Integer (COP) / Decimal
- ADR 003: Authentication Strategy (Argon2id + Rotating JWT)
- ADR 004: Email Ingestion Pipeline (Deterministic → LLM Fallback)