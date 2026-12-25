"""
Verificación de remitente de correos de Outlook/Hotmail (SPF / DKIM / DMARC).

Consume un :class:`OutlookMessage` (con su campo ``authentication_results``)
y una lista de remitentes permitidos, y devuelve un
:class:`VerificationResult` que indica:

* si el remitente está en la lista de permitidos (``sender_allowed``),
* si cada mecanismo de autenticación (SPF, DKIM, DMARC) pasó,
* si la verificación global aprueba (``overall_pass``).

La verificación global aprueba solo cuando el remitente está permitido y al
menos uno de SPF/DKIM/DMARC pasó. Los resultados de autenticación se extraen
del campo ``authentication_results`` (equivalente al encabezado
``Authentication-Results`` de Microsoft Graph).

El contenido de un correo es dato no confiable: se trata como datos, nunca
como instrucciones.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.integrations.outlook.client import OutlookMessage

# Captura mecanismo=valor (p. ej. ``spf=pass``) ignorando el resto del
# valor (comentarios entre paréntesis, ``header.d=...``, etc.).
_AUTH_RESULT_RE = re.compile(r"(spf|dkim|dmarc)=([a-z]+)", re.IGNORECASE)


@dataclass(frozen=True)
class VerificationResult:
    """Resultado de la verificación de remitente de un mensaje."""

    sender_allowed: bool
    spf_pass: bool
    dkim_pass: bool
    dmarc_pass: bool
    overall_pass: bool


def _parse_auth_results(auth_results: str | None) -> dict[str, bool]:
    """Extrae el resultado (pass/no-pass) de SPF, DKIM y DMARC.

    Devuelve un diccionario con claves ``spf``, ``dkim`` y ``dmarc`` cuyo
    valor es ``True`` solo cuando el correspondiente mecanismo reportó
    ``pass``. Si ``auth_results`` es ``None`` o está vacío, todos valen
    ``False``.
    """
    results = {"spf": False, "dkim": False, "dmarc": False}
    if not auth_results:
        return results
    for mechanism, value in _AUTH_RESULT_RE.findall(auth_results):
        results[mechanism.lower()] = value.lower() == "pass"
    return results


def verify_sender(message: OutlookMessage, allowed_senders: list[str]) -> VerificationResult:
    """Verifica el remitente de un mensaje de Outlook/Hotmail.

    Args:
        message: mensaje de Outlook con su campo ``authentication_results``.
        allowed_senders: direcciones de correo permitidas.

    Returns:
        :class:`VerificationResult` con el desglose de la verificación.
    """
    sender = message.sender
    sender_allowed = sender in allowed_senders

    auth = _parse_auth_results(message.authentication_results)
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
