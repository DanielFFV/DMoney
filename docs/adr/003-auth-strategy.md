# ADR 003: Authentication Strategy (Argon2id + Rotating JWT Refresh Tokens)

**Status:** Accepted  
**Date:** 2026-12-22  
**Author:** Architect Agent  
**Reviewers:** Security Reviewer, Code Reviewer

---

## Context

FinControl requires authentication for a personal finance application with:
- Single primary user (personal use), but architecture supports multi-user
- Gmail OAuth integration for email ingestion (read-only)
- High security bar: financial data, PII in emails, OAuth tokens
- Spec mandates specific libraries and patterns

Key constraints from the spec:
- **Password hashing**: Argon2id via `argon2-cffi` (not `passlib`)
- **Tokens**: Short-lived access tokens + rotating refresh tokens
- **JWT library**: `PyJWT` (not `python-jose`)
- **2FA**: Optional TOTP
- **Account lockout**: After failed attempts
- **Google OAuth**: Production mode (unverified, single account) to avoid 7-day refresh token expiry
- **Security gates**: Bandit, Semgrep, gitleaks, OWASP ZAP baseline in CI
- **Logs**: No PII, no tokens, correlation IDs only

---

## Decision

### Password Hashing: Argon2id

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| **Algorithm** | Argon2id | Hybrid of Argon2i (side-channel resistant) and Argon2d (GPU resistant); OWASP recommended |
| **Library** | `argon2-cffi` | Actively maintained, native bindings, simple API |
| **Memory Cost** | 64 MB (2^16 KB) | High enough to deter GPU/ASIC; acceptable for login latency |
| **Time Cost** | 3 iterations | Balance security vs. UX (~100-200ms on modern CPU) |
| **Parallelism** | 1 | Single-threaded; sufficient for memory-hardness |
| **Hash Length** | 32 bytes | Standard |
| **Salt Length** | 16 bytes | Cryptographically random per password |

```python
# app/domain/auth/password.py
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

_ph = PasswordHasher(
    time_cost=3,
    memory_cost=65536,  # 64 MB
    parallelism=1,
    hash_len=32,
    salt_len=16,
    type=Type.ID  # Argon2id
)

def hash_password(password: str) -> str:
    return _ph.hash(password)

def verify_password(password: str, hash: str) -> bool:
    try:
        _ph.verify(hash, password)
        return True
    except VerifyMismatchError:
        return False

def needs_rehash(hash: str) -> bool:
    return _ph.check_needs_rehash(hash)
```

### JWT Token Strategy

#### Access Tokens (Short-Lived)
| Property | Value |
|----------|-------|
| **Lifetime** | 15 minutes (900 seconds) |
| **Algorithm** | RS256 (asymmetric) — private key signs, public key verifies |
| **Payload** | `sub` (user_id), `type: "access"`, `iat`, `exp`, `jti` (unique), `device_id` (optional) |
| **Storage** | Memory only (React state); never `localStorage`/`sessionStorage` |
| **Transmission** | `Authorization: Bearer <token>` header |

#### Refresh Tokens (Rotating, Single-Use)
| Property | Value |
|----------|-------|
| **Lifetime** | 30 days (configurable) |
| **Algorithm** | RS256 (same keypair) |
| **Payload** | `sub` (user_id), `type: "refresh"`, `iat`, `exp`, `jti` (unique), `device_id`, `parent_jti` (for chain detection) |
| **Storage** | HttpOnly, Secure, SameSite=Strict cookie (not accessible to JS) |
| **Rotation** | **Every use**: old token revoked, new token issued with new `jti`, `parent_jti` = old `jti` |
| **Reuse Detection** | If same `jti` presented twice → revoke entire chain (all descendants), force re-login |
| **Revocation List** | In-memory (Redis in future) keyed by `jti` with TTL = token lifetime |

```python
# app/domain/auth/tokens.py
from datetime import datetime, timedelta, timezone
import jwt
from uuid import uuid4

class TokenService:
    def __init__(self, private_key: str, public_key: str, access_ttl: int = 900, refresh_ttl: int = 2_592_000):
        self.private_key = private_key
        self.public_key = public_key
        self.access_ttl = access_ttl
        self.refresh_ttl = refresh_ttl
        self.revoked_jti = set()  # In production: Redis with TTL

    def create_access_token(self, user_id: int, device_id: str | None = None) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": str(user_id),
            "type": "access",
            "iat": now,
            "exp": now + timedelta(seconds=self.access_ttl),
            "jti": uuid4().hex,
        }
        if device_id:
            payload["device_id"] = device_id
        return jwt.encode(payload, self.private_key, algorithm="RS256")

    def create_refresh_token(self, user_id: int, device_id: str, parent_jti: str | None = None) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": str(user_id),
            "type": "refresh",
            "iat": now,
            "exp": now + timedelta(seconds=self.refresh_ttl),
            "jti": uuid4().hex,
            "device_id": device_id,
        }
        if parent_jti:
            payload["parent_jti"] = parent_jti
        return jwt.encode(payload, self.private_key, algorithm="RS256")

    def verify_token(self, token: str, expected_type: str) -> dict:
        payload = jwt.decode(token, self.public_key, algorithms=["RS256"])
        if payload.get("type") != expected_type:
            raise ValueError("Invalid token type")
        if payload["jti"] in self.revoked_jti:
            raise ValueError("Token revoked")
        return payload

    def rotate_refresh_token(self, old_token: str) -> tuple[str, str]:
        """Returns (new_access_token, new_refresh_token). Revokes old refresh token."""
        payload = self.verify_token(old_token, "refresh")
        self.revoked_jti.add(payload["jti"])
        
        # Check for reuse attack
        if payload["jti"] in self.revoked_jti and payload.get("parent_jti") in self.revoked_jti:
            # Chain compromise: revoke all descendants (simplified: force re-login)
            self.revoke_device_chain(payload["device_id"])
            raise SecurityError("Refresh token reuse detected")
        
        user_id = int(payload["sub"])
        device_id = payload["device_id"]
        new_refresh = self.create_refresh_token(user_id, device_id, parent_jti=payload["jti"])
        new_access = self.create_access_token(user_id, device_id)
        return new_access, new_refresh

    def revoke_device_chain(self, device_id: str):
        # In production: scan Redis for all JTIs with this device_id
        pass
```

### Google OAuth 2.0 (Gmail Read-Only)

| Aspect | Decision |
|--------|----------|
| **Scope** | `https://www.googleapis.com/auth/gmail.readonly` |
| **Consent Screen** | **Production mode (unverified)**, single authorized account (the developer) |
| **Rationale** | Testing mode refresh tokens expire in 7 days; production mode (even unverified) avoids this for single-user apps |
| **Token Storage** | Encrypted at rest using Fernet (`cryptography.fernet.Fernet`) |
| **Encryption Key** | Derived from `ENCRYPTION_KEY` env var (32-byte base64) |
| **Revocation** | User can revoke from Google Account → Security → Third-party apps |

```python
# app/integrations/gmail/oauth.py
from cryptography.fernet import Fernet
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

class GmailOAuthService:
    def __init__(self, encryption_key: bytes):
        self.cipher = Fernet(encryption_key)

    def encrypt_tokens(self, credentials: Credentials) -> str:
        """Serialize and encrypt token JSON for DB storage."""
        token_json = credentials.to_json()
        return self.cipher.encrypt(token_json.encode()).decode()

    def decrypt_tokens(self, encrypted: str) -> Credentials:
        token_json = self.cipher.decrypt(encrypted.encode()).decode()
        return Credentials.from_authorized_user_info(json.loads(token_json))

    def refresh_if_needed(self, credentials: Credentials) -> Credentials:
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        return credentials
```

### Account Lockout & 2FA

| Feature | Implementation |
|---------|----------------|
| **Failed Attempts** | Track in Redis/memory: `failed_login:{user_id}` with TTL 15 min |
| **Threshold** | 5 failed attempts → lockout for 15 minutes |
| **Lockout Response** | Generic "invalid credentials" (no user enumeration) |
| **TOTP 2FA** | Optional; `pyotp` library; QR code setup; backup codes (8 single-use) |
| **2FA Enforcement** | Per-user setting; if enabled, required on every login |

### Frontend Token Handling

```typescript
// frontend/src/lib/auth.ts
// Access token: kept in memory (React context/state)
// Refresh token: HttpOnly cookie (set by backend on login/refresh)

// On 401 from API:
async function refreshAccessToken(): Promise<string> {
  const res = await fetch('/api/auth/refresh', {
    method: 'POST',
    credentials: 'include', // Sends HttpOnly cookie
  });
  if (!res.ok) throw new Error('Session expired');
  const { access_token } = await res.json();
  return access_token;
}

// API client interceptor auto-retries with new token
```

### Security Headers (Backend + Frontend)

| Header | Value |
|--------|-------|
| `Content-Security-Policy` | `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' https://api.gmail.com; frame-ancestors 'none'` |
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains` |
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `DENY` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `Permissions-Policy` | `geolocation=(), microphone=(), camera=()` |

### Cookie Settings (Refresh Token)

| Attribute | Value |
|-----------|-------|
| `HttpOnly` | `true` (inaccessible to JavaScript) |
| `Secure` | `true` (HTTPS only) |
| `SameSite` | `Strict` (CSRF protection) |
| `Path` | `/api/auth/refresh` (scoped to refresh endpoint) |
| `Max-Age` | 2,592,000 (30 days) |

---

## Consequences

### Positive
- **Argon2id**: Memory-hard, resistant to GPU/ASIC cracking; industry standard
- **Rotating refresh tokens**: Limits blast radius of token theft; reuse detection catches attackers
- **Short access tokens**: Minimizes window for stolen token misuse
- **HttpOnly cookies**: XSS cannot steal refresh tokens
- **RS256 asymmetric keys**: Public key can be distributed to services; private key only on auth service
- **Production OAuth mode**: Avoids 7-day refresh token expiry for personal use
- **Encrypted token storage**: DB breach doesn't expose Gmail tokens
- **Comprehensive audit trail**: Every token issue/refresh/revocation logged (no PII)

### Negative / Trade-offs
- **RS256 key management**: Requires secure key generation, rotation strategy, backup
- **Refresh token rotation complexity**: More moving parts than static refresh tokens
- **Cookie-based refresh**: Requires HTTPS; `SameSite=Strict` may break some cross-origin flows (mitigated: refresh endpoint same-origin)
- **In-memory revocation list**: Not persistent across restarts (acceptable for personal app; Redis for production)
- **Unverified OAuth consent screen**: Shows Google warning; user must acknowledge (one-time)

### Risks & Mitigations
| Risk | Mitigation |
|------|------------|
| Private key compromise | Rotate keys annually; store in secret manager; short access token TTL limits exposure |
| Refresh token theft + reuse | Rotation + reuse detection revokes chain; short access token limits damage |
| Argon2id DoS (high memory) | Reasonable parameters (64MB, 3 iter); rate limit login endpoint |
| OAuth token leakage in logs | Never log tokens; sanitize error messages; `exclude=True` on Pydantic token fields |
| Clock skew breaking JWT | Use NTP; accept 30s leeway in `exp` validation |

---

## Related ADRs
- ADR 001: Technology Stack Selection (PyJWT, argon2-cffi)
- ADR 002: Money as Integer (no direct relation, but same security-first philosophy)
- ADR 004: Email Ingestion Pipeline (uses Gmail OAuth tokens)

---

## References
- Spec: "Global Constraints > Security libraries" (line 22)
- Spec: "Global Constraints > Google OAuth" (line 23)
- Spec: "Seguridad > Controles obligatorios > Autenticación" (line 131)
- OWASP ASVS Level 2: V2 (Authentication), V3 (Session Management)
- RFC 7519 (JWT), RFC 7636 (PKCE - not used here but referenced)
- Argon2 specification (RFC 9106)
- `argon2-cffi` documentation
- `PyJWT` documentation