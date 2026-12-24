"""
Seguridad: Argon2id para passwords, PyJWT para tokens, TOTP opcional.

Proporciona:
- hash_password / verify_password  (Argon2id)
- create_access_token(user_id) / create_refresh_token(user_id)  (JWT)
- verify_token(token) -> TokenPayload  (valida y devuelve payload tipado)
- Helpers TOTP (estándar RFC 6238, sin dependencias externas)
"""

import base64
import hashlib
import hmac
import struct
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, NamedTuple

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import settings

# Argon2id hasher
ph = PasswordHasher(
    time_cost=settings.argon2_time_cost,
    memory_cost=settings.argon2_memory_cost,
    parallelism=settings.argon2_parallelism,
    hash_len=32,
    salt_len=16,
)


def hash_password(password: str) -> str:
    """Genera hash Argon2id de la contraseña."""
    return ph.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    """Verifica contraseña contra hash Argon2id."""
    try:
        ph.verify(hashed, password)
        return True
    except VerifyMismatchError:
        return False


# ---------------------------------------------------------------------------
# JWT
# ---------------------------------------------------------------------------

ALGORITHM = settings.jwt_algorithm
SECRET_KEY = settings.jwt_secret_key
ACCESS_TOKEN_EXPIRE_MINUTES = settings.jwt_access_token_expire_minutes
REFRESH_TOKEN_EXPIRE_DAYS = settings.jwt_refresh_token_expire_days


class TokenPayload(NamedTuple):
    """Payload decodificado de un JWT de FinControl."""

    user_id: int
    token_type: str  # "access" | "refresh"
    exp: int
    jti: str


def create_access_token(user_id: int, expires_delta: timedelta | None = None) -> str:
    """Crea token de acceso JWT con expiración de 15 min (por defecto)."""
    expire = datetime.now(UTC) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode = {
        "sub": str(user_id),
        "exp": expire,
        "type": "access",
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(user_id: int) -> str:
    """Crea refresh token JWT con expiración de 7 días (rotatable)."""
    expire = datetime.now(UTC) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode = {
        "sub": str(user_id),
        "exp": expire,
        "type": "refresh",
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def create_token_pair(user_id: int) -> tuple[str, str]:
    """Crea par access + refresh token para un usuario."""
    access = create_access_token(user_id)
    refresh = create_refresh_token(user_id)
    return access, refresh


def decode_token(token: str) -> dict[str, Any]:
    """Decodifica y valida token JWT (devuelve payload crudo)."""
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])


def verify_token(token: str) -> TokenPayload | None:
    """Valida un JWT y devuelve su payload tipado, o None si es inválido."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None

    user_id_raw = payload.get("sub")
    if user_id_raw is None:
        return None

    return TokenPayload(
        user_id=int(user_id_raw),
        token_type=payload.get("type", ""),
        exp=int(payload["exp"]),
        jti=str(payload.get("jti", "")),
    )


# ---------------------------------------------------------------------------
# TOTP (RFC 6238) — helpers puros, sin dependencias externas
# ---------------------------------------------------------------------------

TOTP_INTERVAL = 30  # segundos
TOTP_DIGITS = 6
TOTP_WINDOW = 1  # pasos de tolerancia a cada lado (clock drift)


def generate_totp_secret() -> str:
    """Genera un secreto TOTP aleatorio codificado en base32."""
    random_bytes = uuid.uuid4().bytes + uuid.uuid4().bytes  # 32 bytes
    return base64.b32encode(random_bytes).decode("ascii").rstrip("=")


def _decode_secret(secret: str) -> bytes:
    """Decodifica un secreto base32 (agrega padding si falta)."""
    padded = secret + "=" * ((8 - len(secret) % 8) % 8)
    return base64.b32decode(padded.upper())


def compute_totp(secret: str, time_step: int | None = None) -> str:
    """Calcula el código TOTP de 6 dígitos para un secreto dado."""
    if time_step is None:
        time_step = int(time.time()) // TOTP_INTERVAL

    secret_bytes = _decode_secret(secret)
    counter = struct.pack(">Q", time_step)
    hmac_hash = hmac.new(secret_bytes, counter, hashlib.sha1).digest()

    # Dynamic truncation (RFC 4226)
    offset = hmac_hash[-1] & 0x0F
    truncated = hmac_hash[offset : offset + 4]
    code_int = struct.unpack(">I", truncated)[0] & 0x7FFFFFFF
    code = code_int % (10**TOTP_DIGITS)
    return f"{code:0{TOTP_DIGITS}d}"


def verify_totp_code(secret: str, code: str, window: int = TOTP_WINDOW) -> bool:
    """Verifica un código TOTP contra el secreto, con tolerancia de reloj."""
    if not code.isdigit() or len(code) != TOTP_DIGITS:
        return False

    current_step = int(time.time()) // TOTP_INTERVAL
    for offset in range(-window, window + 1):
        expected = compute_totp(secret, current_step + offset)
        if hmac.compare_digest(expected, code):
            return True
    return False
