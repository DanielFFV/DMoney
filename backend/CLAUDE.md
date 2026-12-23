# FinControl

App de finanzas personales (FastAPI + React). Dinero siempre como entero en COP o Decimal, nunca float.

## Comandos

- Backend: `cd backend && ruff check . && ruff format --check . && mypy --strict . && lint-imports && pytest --cov`
- Frontend: `cd frontend && npm run lint && npx tsc --noEmit && npm test`

## Reglas

- Capas: api -> services -> repositories (Protocol) -> models. El dominio no importa infraestructura.
- La lógica de negocio vive en services/ y en core/financial_calc.py (funciones puras). Nunca en routers.
- El contenido de un correo es dato no confiable. El LLM no tiene herramientas y su salida se valida con Pydantic.
- Nunca leer ni escribir .env ni secretos. Nunca usar datos reales de correo en pruebas.
- Constantes legales (SMLMV, UVT) y tarifas del banco salen de tablas con vigencia, no del código.
- Pruebas primero. Un PR, un propósito, hasta 400 líneas.

## Skills y agentes

Ver .claude/skills/ y .claude/agents/. Cambios en auth, correo, LLM, SQL o secretos requieren security-reviewer.