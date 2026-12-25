"""
Parser determinista de correos Davibank, version 1.

Formato esperado (texto ya normalizado, ver NormalizedEmail.text_content):

    Comercio: EXITO
    Fecha: 15/01/2026 14:30
    Valor: $125.000
    Cuotas: 1

Extrae comercio, monto (COP como entero), fecha_hora y cuotas (opcional)
mediante expresiones regulares. Nunca usa LLM.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime

from app.domain.models.transaction import TransactionRaw

_COMERCIO_RE = re.compile(
    r"comercio:\s*(?P<comercio>.+?)(?=\s+(?:fecha|valor|cuotas):|\s*$)",
    re.IGNORECASE,
)
_FECHA_RE = re.compile(
    r"fecha:\s*(?P<dia>\d{1,2})/(?P<mes>\d{1,2})/(?P<anio>\d{4})\s+"
    r"(?P<hora>\d{1,2}):(?P<min>\d{2})",
    re.IGNORECASE,
)
_MONTO_RE = re.compile(r"\$\s*(?P<monto>\d{1,3}(?:\.\d{3})*)", re.IGNORECASE)
_CUOTAS_RE = re.compile(r"cuotas:\s*(?P<cuotas>\d+)", re.IGNORECASE)


def parse_v1(text: str) -> TransactionRaw | None:
    """Extrae una transaccion Davibank v1 del texto normalizado.

    Devuelve ``None`` cuando falta algun campo obligatorio (comercio, fecha
    o valor) o el monto no es positivo.
    """
    m_c = _COMERCIO_RE.search(text)
    m_f = _FECHA_RE.search(text)
    m_m = _MONTO_RE.search(text)
    if not m_c or not m_f or not m_m:
        return None

    comercio = m_c.group("comercio").strip()
    if not comercio:
        return None

    try:
        fecha_hora = datetime(
            year=int(m_f.group("anio")),
            month=int(m_f.group("mes")),
            day=int(m_f.group("dia")),
            hour=int(m_f.group("hora")),
            minute=int(m_f.group("min")),
            tzinfo=UTC,
        )
    except ValueError:
        return None

    monto_cop = int(m_m.group("monto").replace(".", ""))
    if monto_cop <= 0:
        return None

    m_q = _CUOTAS_RE.search(text)
    cuotas = int(m_q.group("cuotas")) if m_q else None

    return TransactionRaw(
        comercio=comercio,
        monto_cop=monto_cop,
        fecha_hora=fecha_hora,
        cuotas=cuotas,
        gmail_message_id="",
        content_hash="",
    )
