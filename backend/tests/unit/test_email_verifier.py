"""
Tests unitarios para app.integrations.gmail.verifier.

TDD: estos tests definen el contrato de verificación de remitente y fallan
antes de la implementación. Nunca se llaman a servicios externos ni se usan
credenciales ni datos reales de correo.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.integrations.gmail.client import GmailMessage
from app.integrations.gmail.verifier import VerificationResult, verify_sender

_FIXED_TIME = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)
_ALLOWED = ["alertas@davibank.com"]


def _message(sender: str, headers: dict[str, str] | None = None) -> GmailMessage:
    """Construye un GmailMessage mínimo con los encabezados indicados."""
    return GmailMessage(
        message_id="msg1",
        thread_id="thread1",
        snippet="",
        subject="Estado de cuenta",
        sender=sender,
        received_at=_FIXED_TIME,
        history_id="1",
        headers=headers or {},
    )


# ---------------------------------------------------------------------------
# VerificationResult
# ---------------------------------------------------------------------------


def test_verification_result_fields() -> None:
    """VerificationResult expone los cinco campos esperados como booleanos."""
    result = VerificationResult(
        sender_allowed=True,
        spf_pass=False,
        dkim_pass=True,
        dmarc_pass=False,
        overall_pass=True,
    )
    assert result.sender_allowed is True
    assert result.spf_pass is False
    assert result.dkim_pass is True
    assert result.dmarc_pass is False
    assert result.overall_pass is True


# ---------------------------------------------------------------------------
# sender_allowed
# ---------------------------------------------------------------------------


def test_rejects_sender_not_in_list() -> None:
    """Un remitente fuera de la lista de permitidos no se verifica aunque pase auth."""
    msg = _message("fake@bank.com", {"authentication-results": "spf=pass"})
    result = verify_sender(msg, _ALLOWED)

    assert not result.overall_pass
    assert not result.sender_allowed


def test_sender_in_list_is_allowed() -> None:
    """Un remitente en la lista de permitidos se marca como permitido."""
    msg = _message("alertas@davibank.com", {"authentication-results": "spf=pass"})
    result = verify_sender(msg, _ALLOWED)

    assert result.sender_allowed


# ---------------------------------------------------------------------------
# SPF / DKIM / DMARC parsing
# ---------------------------------------------------------------------------


def test_spf_pass_makes_overall_pass() -> None:
    """SPF=pass con remitente permitido da overall_pass=True."""
    msg = _message("alertas@davibank.com", {"authentication-results": "spf=pass"})
    result = verify_sender(msg, _ALLOWED)

    assert result.spf_pass is True
    assert result.overall_pass is True


def test_spf_fail_makes_overall_fail() -> None:
    """SPF=fail sin otros mecanismos que pasen da overall_pass=False."""
    msg = _message("alertas@davibank.com", {"authentication-results": "spf=fail"})
    result = verify_sender(msg, _ALLOWED)

    assert result.spf_pass is False
    assert result.overall_pass is False


def test_dkim_pass_makes_overall_pass() -> None:
    """DKIM=pass solo basta para overall_pass=True."""
    msg = _message("alertas@davibank.com", {"authentication-results": "dkim=pass"})
    result = verify_sender(msg, _ALLOWED)

    assert result.dkim_pass is True
    assert result.overall_pass is True


def test_dmarc_pass_makes_overall_pass() -> None:
    """DMARC=pass solo basta para overall_pass=True."""
    msg = _message("alertas@davibank.com", {"authentication-results": "dmarc=pass"})
    result = verify_sender(msg, _ALLOWED)

    assert result.dmarc_pass is True
    assert result.overall_pass is True


def test_all_mechanisms_fail_makes_overall_fail() -> None:
    """Ningún mecanismo pasa -> overall_pass=False aunque el remitente esté permitido."""
    msg = _message(
        "alertas@davibank.com",
        {"authentication-results": "spf=fail; dkim=fail; dmarc=fail"},
    )
    result = verify_sender(msg, _ALLOWED)

    assert result.spf_pass is False
    assert result.dkim_pass is False
    assert result.dmarc_pass is False
    assert result.overall_pass is False


def test_not_allowed_sender_fails_even_when_auth_passes() -> None:
    """Remitente no permitido falla aunque SPF/DKIM/DMARC pasen."""
    msg = _message(
        "otro@banco.com",
        {"authentication-results": "spf=pass; dkim=pass; dmarc=pass"},
    )
    result = verify_sender(msg, _ALLOWED)

    assert not result.sender_allowed
    assert result.spf_pass is True
    assert result.dkim_pass is True
    assert result.dmarc_pass is True
    assert not result.overall_pass


def test_missing_authentication_results_header() -> None:
    """Sin encabezado Authentication-Results todos los mecanismos fallan."""
    msg = _message("alertas@davibank.com", {})
    result = verify_sender(msg, _ALLOWED)

    assert result.spf_pass is False
    assert result.dkim_pass is False
    assert result.dmarc_pass is False
    assert result.overall_pass is False


def test_gmail_style_auth_results_header() -> None:
    """Encabezado completo al estilo Gmail con comentarios entre paréntesis."""
    msg = _message(
        "alertas@davibank.com",
        {
            "authentication-results": (
                "mx.google.com; "
                "spf=pass (google.com: domain of alertas@davibank.com designates "
                "203.0.113.5 as permitted sender) smtp.mailfrom=alertas@davibank.com; "
                "dkim=pass header.i=@davibank.com; "
                "dmarc=pass (p=NONE sp=NONE dis=NONE) header.from=davibank.com"
            )
        },
    )
    result = verify_sender(msg, _ALLOWED)

    assert result.spf_pass is True
    assert result.dkim_pass is True
    assert result.dmarc_pass is True
    assert result.overall_pass is True


def test_auth_results_case_insensitive() -> None:
    """Los valores de mecanismos se comparan sin distinguir mayúsculas."""
    msg = _message(
        "alertas@davibank.com",
        {"authentication-results": "SPF=PASS; DKIM=PASS; DMARC=PASS"},
    )
    result = verify_sender(msg, _ALLOWED)

    assert result.spf_pass is True
    assert result.dkim_pass is True
    assert result.dmarc_pass is True
    assert result.overall_pass is True


def test_softfail_and_neutral_do_not_count_as_pass() -> None:
    """softfail y neutral no se tratan como pass."""
    msg = _message(
        "alertas@davibank.com",
        {"authentication-results": "spf=softfail; dkim=neutral; dmarc=none"},
    )
    result = verify_sender(msg, _ALLOWED)

    assert result.spf_pass is False
    assert result.dkim_pass is False
    assert result.dmarc_pass is False
    assert result.overall_pass is False


if __name__ == "__main__":
    pytest.main([__file__])
