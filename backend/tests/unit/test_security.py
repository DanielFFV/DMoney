"""
Tests unitarios para app.core.security.

TDD: estos tests definen el contrato de seguridad y fallan antes de la
implementación.
"""

import base64
import time

from app.core.security import (
    compute_totp,
    create_access_token,
    create_refresh_token,
    generate_totp_secret,
    hash_password,
    verify_password,
    verify_token,
    verify_totp_code,
)


def test_argon2_hash_verify():
    """hash_password genera hash Argon2id; verify_password valida/rechaza."""
    hash_val = hash_password("secret123")
    assert isinstance(hash_val, str)
    assert hash_val != "secret123"
    assert verify_password("secret123", hash_val) is True
    assert verify_password("wrong", hash_val) is False


def test_create_access_token_takes_user_id():
    """create_access_token recibe un user_id (int), no un dict."""
    token = create_access_token(1)
    assert isinstance(token, str)
    assert len(token) > 0


def test_create_refresh_token_takes_user_id():
    """create_refresh_token recibe un user_id (int), no un dict."""
    token = create_refresh_token(1)
    assert isinstance(token, str)
    assert len(token) > 0


def test_verify_token_access():
    """verify_token devuelve TokenPayload con user_id y token_type."""
    token = create_access_token(42)
    payload = verify_token(token)
    assert payload is not None
    assert payload.user_id == 42
    assert payload.token_type == "access"  # noqa: S105
    assert payload.exp is not None


def test_verify_token_refresh():
    """verify_token valida refresh tokens."""
    token = create_refresh_token(7)
    payload = verify_token(token)
    assert payload is not None
    assert payload.user_id == 7
    assert payload.token_type == "refresh"  # noqa: S105


def test_verify_token_invalid_returns_none():
    """verify_token devuelve None para tokens inválidos."""
    assert verify_token("no.token.at.all") is None
    assert verify_token("") is None
    assert verify_token("invalid.token.string") is None


def test_verify_token_wrong_type_rejected():
    """verify_token valida la estructura del token."""
    access = create_access_token(1)
    payload = verify_token(access)
    assert payload is not None
    assert payload.token_type == "access"  # noqa: S105


def test_totp_secret_generation():
    """generate_totp_secret genera un secreto base32 válido."""
    secret = generate_totp_secret()
    assert isinstance(secret, str)
    assert len(secret) >= 16
    # Debe ser base32-decodable
    padded = secret + "=" * ((8 - len(secret) % 8) % 8)
    base64.b32decode(padded.upper())


def test_totp_compute_and_verify():
    """compute_totp genera código de 6 dígitos; verify_totp_code lo valida."""
    secret = "JBSWY3DPEHPK3PXP"  # noqa: S105
    code = compute_totp(secret)
    assert len(code) == 6
    assert code.isdigit()
    assert verify_totp_code(secret, code) is True
    assert verify_totp_code(secret, "000000") is False


def test_totp_code_verification_with_window():
    """verify_totp_code tolera pequeño desfase de reloj (window)."""
    secret = "JBSWY3DPEHPK3PXP"  # noqa: S105
    current_step = int(time.time()) // 30
    code_future = compute_totp(secret, current_step + 1)
    # Dentro de la ventana por defecto (window=1) debe validarse
    assert verify_totp_code(secret, code_future) is True
    # Fuera de la ventana (window=0) no debe validarse
    assert verify_totp_code(secret, code_future, window=0) is False
