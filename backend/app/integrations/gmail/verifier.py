"""
Verificación de remitente de correos de Gmail (SPF / DKIM / DMARC).

Consume un :class:`GmailMessage` (con sus encabezados) y una lista de
remitentes permitidos, y devuelve un :class:`VerificationResult` que indica:

* si el remitente está en la lista de permitidos (``sender_allowed``),
* si cada mecanismo de autenticación (SPF, DKIM, DMARC) pasó,
* si la verificación global aprueba (``overall_pass``).

La verificación global aprueba solo cuando el remitente está permitido y al
menos uno de SPF/DKIM/DMARC pasó. Los resultados de autenticación se extraen
del encabezado ``Authentication-Results``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.integrations.gmail.client import GmailMessage

_HEADER_AUTH_RESULTS = "authentication-results"

# Captura mecanismo=valor (p. ej. ``spf=pass``) ignorando el resto del
# encabezado (comentarios entre paréntesis, ``header.d=...``, etc.).
_AUTH_RESULT_RE = re.compile(r"(spf|dkim|dmarc)=([a-z]+)", re.IGNORECASE)


@dataclass(frozen=True)
class VerificationResult:
    """Resultado de la verificación de remitente de un mensaje."""

    sender_allowed: bool
    spf_pass: bool
    dkim_pass: bool
    dmarc_pass: bool
    overall_pass: bool


def _parse_auth_results(headers: dict[str, str]) -> dict[str, bool]:
    """Extrae el resultado (pass/no-pass) de SPF, DKIM y DMARC.

    Devuelve un diccionario con claves ``spf``, ``dkim`` y ``dmarc`` cuyo
    valor es ``True`` solo cuando el correspondiente mecanismo reportó
    ``pass`` en el encabezado ``Authentication-Results``. Si el encabezado
    falta, todos valen ``False``.
    """
    raw = headers.get(_HEADER_AUTH_RESULTS, "")
    results = {"spf": False, "dkim": False, "dmarc": False}
    if not raw:
        return results
    for mechanism, value in _AUTH_RESULT_RE.findall(raw):
        results[mechanism.lower()] = value.lower() == "pass"
    return results


def verify_sender(message: GmailMessage, allowed_senders: list[str]) -> VerificationResult:
    """Verifica el remitente de un mensaje de Gmail.

    Args:
        message: mensaje de Gmail con sus encabezados (incluido
            ``Authentication-Results``).
        allowed_senders: direcciones de correo permitidas.

    Returns:
        :class:`VerificationResult` con el desglose de la verificación.
    """
    sender = message.sender
    sender_allowed = sender in allowed_senders

    auth = _parse_auth_results(message.headers)
    spf_pass = auth["spf"]
    dkim_pass = auth["dkim"]
    dmarc_pass = auth["dmarc"]

    overall_pass = sender_allowed and (spf_pass or dkim_pass or dmarc_pass)

    return VerificationResult(
        sender_allowed=sender_allowed,
        spf_pass=spf_pass,
        dkim_pass=dkim_pass,
        dmarc_pass=dmarc_pass,
        overall_pass=overall_pass,
    )
