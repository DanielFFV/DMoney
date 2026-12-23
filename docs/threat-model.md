# FinControl Threat Model (STRIDE)

> Based on the spec section "Seguridad > Amenazas de esta canalización" and OWASP ASVS Level 2 / OWASP Top 10 / OWASP Top 10 for LLM Applications.

---

## System Overview

FinControl is a personal finance platform with:
- **Backend**: FastAPI (Python 3.12), SQLAlchemy 2.0, PostgreSQL/SQLite
- **Frontend**: React 18 + TypeScript + Vite
- **Email Ingestion**: Gmail API (read-only) → Davibank email parsing → deterministic parser → LLM fallback
- **Auth**: Argon2id password hashing, rotating JWT refresh tokens, optional TOTP 2FA
- **Money Handling**: Integers in COP (no centavos) or `Decimal` — never `float`

---

## STRIDE Analysis

| Threat Category | Threat | Description | Likelihood | Impact | Mitigations / Controls |
|----------------|--------|-------------|------------|--------|------------------------|
| **Spoofing** | Fake/spoofed email from Davibank | Attacker sends forged email mimicking Davibank notifications to inject false transactions | Medium | High | ✅ Sender allowlist (`DAVIBANK_SENDERS`)<br>✅ SPF/DKIM/DMARC `pass` verification on `Authentication-Results` header<br>✅ Reject & log non-compliant emails |
| **Spoofing** | Gmail OAuth token theft | Attacker steals stored refresh/access tokens to read user's email | Low | Critical | ✅ Encryption at rest (Fernet or secret manager)<br>✅ Never in logs<br>✅ Read-only scope (`gmail.readonly`)<br>✅ Revocable from Google account |
| **Spoofing** | User impersonation via stolen JWT | Attacker uses stolen access token to impersonate user | Medium | High | ✅ Short-lived access tokens (15 min)<br>✅ Rotating refresh tokens (single-use)<br>✅ Token binding to device/IP (optional)<br>✅ Argon2id for password verification |
| **Tampering** | Email content modification in transit | MITM modifies email before ingestion | Low | High | ✅ Gmail API over TLS 1.2+<br>✅ DKIM signature validation (cryptographic integrity) |
| **Tampering** | LLM prompt injection via email content | Malicious email contains hidden instructions to manipulate LLM output | Medium | High | ✅ Email content marked as DATA (`<correo>...</correo>`), not instructions<br>✅ LLM has no tools, no data access, structured output only<br>✅ Temperature 0, max 300 tokens<br>✅ Output validated by Pydantic + business rules<br>✅ Human review queue on validation failure |
| **Tampering** | Amount fabricated by LLM fallback | LLM extracts incorrect amount when deterministic parser fails | Low | Medium | ✅ LLM fallback only when deterministic parser fails<br>✅ Cross-validation with rules (amount > 0, COP, date near receipt)<br>✅ Human review queue on failure<br>✅ Continuous evaluation with golden test cases |
| **Tampering** | SQL injection via API inputs | Attacker injects SQL through API parameters | Low | Critical | ✅ SQLAlchemy ORM with parameterized queries<br>✅ Pydantic strict validation on all inputs<br>✅ No raw SQL concatenation |
| **Tampering** | Database tampering (direct access) | Attacker with DB access modifies financial records | Low | Critical | ✅ Encryption at rest (disk/DB level)<br>✅ Field-level encryption for tokens<br>✅ Audit logs (insert/update/delete on financial tables)<br>✅ Backups encrypted |
| **Repudiation** | User denies making a transaction | User claims they didn't authorize a recorded expense | Low | Medium | ✅ Gmail `message_id` + content hash stored for audit trail<br>✅ Immutable `email_ingestion_log` with result/reason (no email body)<br>✅ Correlation IDs in logs |
| **Repudiation** | Admin denies config change | Administrator denies changing Davibank rates or constants | Low | Medium | ✅ Audit log on all parameter changes (rates, SMLMV, UVT)<br>✅ Versioned constants table with validity periods |
| **Information Disclosure** | PII/email content sent to LLM provider | Card numbers, names, emails sent to external LLM API | Medium | High | ✅ Pre-redaction: card numbers, account numbers, names, emails<br>✅ Minimum text sent (only relevant snippet)<br>✅ Provider with no-retention/no-training terms<br>✅ Call logged without content |
| **Information Disclosure** | Financial data in logs | Amounts, merchants, email bodies logged | Medium | High | ✅ Structured logging without PII/financial details<br>✅ Correlation IDs only<br>✅ No email bodies in logs |
| **Information Disclosure** | Token exposure in logs/errors | Gmail OAuth tokens or JWTs appear in error traces | Low | Critical | ✅ Never log tokens<br>✅ Error sanitization middleware<br>✅ Sensitive fields marked in Pydantic (`exclude=True`) |
| **Information Disclosure** | Cross-user data access | User A accesses User B's financial data | Medium | High | ✅ Every query filters by `user_id`<br>✅ Cross-account access tests in CI<br>✅ Response schemas exclude internal fields |
| **Denial of Service** | Gmail API rate limiting / quota exhaustion | Excessive sync requests hit Google quotas | Medium | Medium | ✅ Incremental sync with `history.list`<br>✅ Rate limiting on sync endpoint<br>✅ Exponential backoff on 429 |
| **Denial of Service** | LLM API cost runaway | Malicious/buggy code triggers excessive LLM calls | Low | Medium | ✅ Daily spend cap on LLM usage<br>✅ Kill switch to disable LLM fallback (parser-only mode)<br>✅ Max 300 tokens per call |
| **Denial of Service** | Large email payloads | Oversized emails cause memory/processing issues | Low | Low | ✅ Size limit on email fetch<br>✅ HTML→text normalization with size cap<br>✅ Tracking pixel/link removal before processing |
| **Elevation of Privilege** | Auth bypass via JWT algorithm confusion | Attacker forges token with `alg: none` or key confusion | Low | Critical | ✅ PyJWT with explicit algorithm (`RS256`/`HS256`)<br>✅ No `alg: none` support<br>✅ Key rotation strategy |
| **Elevation of Privilege** | Password brute force | Attacker guesses weak passwords | Medium | High | ✅ Argon2id (memory-hard)<br>✅ Account lockout after N failed attempts<br>✅ Optional TOTP 2FA |
| **Elevation of Privilege** | Refresh token replay | Stolen refresh token used multiple times | Medium | High | ✅ Rotating refresh tokens (single-use)<br>✅ Revoke on reuse detection<br>✅ Short access token lifetime |
| **Elevation of Privilege** | Path traversal in file uploads | Future feature: receipt upload allows `../` escape | Low | High | ✅ No file upload in MVP<br>✅ If added: secure filename handling, storage outside webroot |

---

## Data Flow Diagram (Textual)

```
[User Browser] ↔ HTTPS ↔ [FastAPI Backend] ↔ [PostgreSQL]
       ↑                                    ↑
       │                                    │
       └───── [React Frontend] ←────────────┘
                    │
                    ▼
           [Gmail API (read-only)]
                    │
                    ▼
         [Email Ingestion Pipeline]
         1. Sync (history.list)
         2. Verify Sender + SPF/DKIM/DMARC
         3. Normalize (HTML→text, dedup hash)
         4. Deterministic Parser (versioned)
         5. LLM Fallback (redacted, structured, no tools)
         6. Validate (Pydantic + rules)
         7. Idempotent Store (message_id + hash)
         8. Enrich (category, installments)
```

---

## Trust Boundaries

| Boundary | Description | Controls |
|----------|-------------|----------|
| **User ↔ Frontend** | Browser to React app | HTTPS, CSP, HSTS, `X-Content-Type-Options`, HttpOnly/SameSite cookies |
| **Frontend ↔ Backend** | API calls with JWT | Short-lived access tokens, CORS restricted, input validation (Pydantic/Zod) |
| **Backend ↔ Database** | SQLAlchemy ORM | Parameterized queries, field-level encryption for secrets, audit triggers |
| **Backend ↔ Gmail API** | OAuth 2.0 read-only | Encrypted token storage, minimal scope, revocable |
| **Backend ↔ LLM Provider** | HTTP API (fallback only) | Redaction, structured output, no tools, spend cap, kill switch |
| **Email Content → LLM** | Untrusted data crossing trust boundary | **Critical**: Content marked as DATA, not instructions; output validated; human review queue |

---

## Security Gates in CI (Enforced)

| Tool | Scope | Blocks On |
|------|-------|-----------|
| **gitleaks** | Code + history | Any finding |
| **Bandit** | Python code | High severity |
| **Semgrep** | Python (OWASP Top 10) | High severity |
| **pip-audit** | Python deps | High/critical without documented exception |
| **npm audit** | Node deps | High/critical |
| **Trivy** | Container images + IaC | High/critical |
| **OWASP ZAP (baseline)** | Running test env | Medium+ alerts before release |
| **security-reviewer agent** | Auth, email, LLM, SQL, secrets | Critical findings unresolved |

---

## Person-Approved Decisions (Never Automated)

- OAuth scope/permission changes
- New security dependencies (crypto, auth, secrets mgmt)
- Destructive database migrations
- Authentication flow changes
- Any production deployment

---

## References

- OWASP ASVS Level 2
- OWASP Top 10 (2021)
- OWASP Top 10 for LLM Applications
- Spec: "Seguridad > Amenazas de esta canalización" (lines 110-119 in plan)
- Spec: "Seguridad > Controles obligatorios" (lines 127-139 in plan)
- Spec: "Seguridad > Puertas de seguridad en CI" (lines 141-150 in plan)