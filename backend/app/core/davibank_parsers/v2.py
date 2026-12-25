"""
Parser determinista de correos Davibank, version 2.

Formato esperado (texto ya normalizado, ver NormalizedEmail.text_content):

    Establecimiento: EXITO S.A.S.
    Fecha y hora: 2026-01-15 14:30:00
    Monto: $125.000 COP
    Cuotas: 1

Difiere de v1 en las etiquetas (Establecimiento/Monto) y en el formato de
fecha (ISO AAAA-MM-DD HH:MM:SS). Extrae los mismos campos que v1 mediante
expresiones regulares. Nunca usa LLM.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime

from app.domain.models.transaction import TransactionRaw

_ESTABLECIMIENTO_RE = re.compile(
    r"establecimiento:\s*(?P<establecimiento>.+?)(?=\s+(?:fecha\s+y\s*hora|monto|cuotas):|\s*$)",
    re.IGNORECASE,
)
_FECHA_RE = re.compile(
    r"fecha\s*y\s*hora:\s*(?P<anio>\d{4})-(?P<mes>\d{2})-(?P<dia>\d{2})\s+"
    r"(?P<hora>\d{1,2}):(?P<min>\d{2}):?(?P<seg>\d{2})?",
    re.IGNORECASE,
)
_MONTO_RE = re.compile(r"\$\s*(?P<monto>\d{1,3}(?:\.\d{3})*)", re.IGNORECASE)
_CUOTAS_RE = re.compile(r"cuotas:\s*(?P<cuotas>\d+)", re.IGNORECASE)


def parse_v2(text: str) -> TransactionRaw | None:
    """Extrae una transaccion Davibank v2 del texto normalizado.

    Devuelve ``None`` cuando falta algun campo obligatorio (establecimiento,
    fecha o monto) o el monto no es positivo.
    """
    m_e = _ESTABLECIMIENTO_RE.search(text)
    m_f = _FECHA_RE.search(text)
    m_m = _MONTO_RE.search(text)
    if not m_e or not m_f or not m_m:
        return None

    comercio = m_e.group("establecimiento").strip()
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
