---
name: security-baseline
description: Lista ASVS y OWASP LLM Top 10 adaptada, manejo de tokens, logs sin datos personales. Se activa en auth, SQL, secretos, OAuth, LLM.
---
# Baseline de Seguridad - FinControl

## Marco de referencia

- **OWASP ASVS Nivel 2** (adaptado a app personal)
- **OWASP Top 10 2021**
- **OWASP Top 10 para LLM** (2023/2024)
- **STRIDE** para modelado de amenazas (architect)
- **Ley 1581/2012** (protección datos Colombia) — si crece a multi-usuario

## Controles obligatorios por área

### Autenticación (ASVS V2, V3)
| Control | Implementación |
|---------|----------------|
| Contraseñas | Argon2id (`argon2-cffi`), time_cost=3, memory_cost=64MB, parallelism=4 |
| Tokens acceso | JWT (PyJWT), HS256, 15 min expiración, claims: `sub`, `iat`, `exp`, `type=access` |
| Refresh tokens | Rotativos, 30 días, almacenados en DB con hash, revocación por uso |
| Bloqueo | 5 intentos fallidos → 15 min lockout (tabla `auth_attempts`) |
| 2FA (opcional) | TOTP (RFC 6238), `pyotp`, backup codes |

### Autorización (ASVS V4)
- **Cada query filtra por `user_id`** — nuca confiar en ID del path.
- Pruebas de acceso entre cuentas (test cross-user access).
- Response schemas no exponen campos internos (`id`, `hashed_password`, `refresh_token_hash`).

### Datos (ASVS V7, V9)
| Dato | Protección |
|------|------------|
| En reposo | Disco cifrado (LUKS) o DB cifrada (TDE). Backups cifrados (age/GPG). |
| En tránsito | TLS 1.3 obligatorio (HSTS, certbot/Let's Encrypt). |
| Campo sensible | Tokens Gmail → Fernet (`cryptography`) antes de guardar. |
| PII en logs | **NUNCA** loguear: montos+comercio, cuerpos de email, tokens, passwords. Solo IDs de correlación. |

### Entradas (ASVS V5)
- **Pydantic v2 estricto** en todos los endpoints (`model_config = ConfigDict(extra='forbid')`).
- SQLAlchemy 2.0 **solo parámetros** (`text()` con `bindparams`, ORM) — cero concatenación SQL.
- Límites: body ≤ 1MB, rate limit 100 req/min/IP (slowapi).

### Secretos (ASVS V12)
- **Solo variables de entorno** o gestor de secretos (AWS Secrets Manager, GCP Secret Manager, 1Password CLI).
- `.env.example` **sin valores reales**.
- `.gitignore` incluye `.env`, `.env.*`, `secrets/`.
- **gitleaks en CI** — cero hallazgos.

### Frontend (ASVS V13, V14)
- **CSP**: `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'`
- **HSTS**: `max-age=31536000; includeSubDomains; preload`
- **X-Content-Type-Options**: `nosniff`
- **Referrer-Policy**: `strict-origin-when-cross-origin`
- **Tokens**: Cookie `HttpOnly; Secure; SameSite=Strict` — **nunca** `localStorage`.
- **Sin** `dangerouslySetInnerHTML`, `eval()`, `innerHTML` sin sanitizar (DOMPurify si necesario).

### LLM (OWASP LLM Top 10)
| Riesgo | Control |
|--------|---------|
| LLM01: Prompt Injection | Correo como DATO (`<correo>...</correo>`), sin herramientas, salida JSON validada |
| LLM02: Insecure Output Handling | Pydantic estricto + reglas de negocio (monto > 0, fecha cercana) |
| LLM03: Training Data Poisoning | Proveedor sin retención/entrenamiento, datos sintéticos en eval |
| LLM04: Model DoS | `max_tokens=300`, timeout 10s, rate limit diario |
| LLM05: Supply Chain | Modelo versionado, hash en config, evaluación continua |
| LLM06: Permission Issues | LLM **sin herramientas**, solo extracción |
| LLM07: Data Leakage | Redacción previa, logs sin contenido, proveedor sin retención |
| LLM08: Excessive Agency | N/A — sin herramientas |
| LLM09: Overreliance | Parser determinista primero, LLM solo fallback, cola humana |
| LLM10: Model Theft | N/A — modelo externo |

### Logs y monitoreo
- **Correlation ID** (UUID) en cada request → propagado a logs, DB, colas.
- Alertas: >10 auth fallidos/5min/IP, >50 req/min/IP, errores 5xx >1%/5min.
- **Nunca**: monto+comercio juntos, email body, tokens, passwords, PII.

## Puertas de seguridad en CI (ver `.github/workflows/ci.yml`)

| Herramienta | Config | Bloquea |
|-------------|--------|---------|
| **gitleaks** | `--config .gitleaks.toml` | Cualquier hallazgo |
| **Bandit** | `-r backend/app -ll` (low+) | Severidad alta |
| **Semgrep** | `--config p/owasp-top-ten` | Severidad alta |
| **pip-audit** | `-r backend/requirements.txt` | Alta/crítica sin excepción |
| **npm audit** | `--audit-level=high` | Alta |
| **Trivy** | `trivy fs --severity HIGH,CRITICAL` | Alta/crítica |
| **OWASP ZAP** | Baseline scan vs staging | Alertas media+ |

## Excepciones documentadas

Solo con aprobación humana y ADR:
- Dependencia con CVE alta/crítica sin fix → documentar mitigación, fecha de revisión.
- Regla Bandit/Semgrep falso positivo → suppress comment con justificación.