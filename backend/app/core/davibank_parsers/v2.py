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

from app.core.davibank_parsers._common import _build_raw, _parse_cuotas, _parse_fecha, _parse_monto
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


def parse_v2(text: str) -> TransactionRaw | None:
    """Extrae una transaccion Davibank v2 del texto normalizado.

    Devuelve ``None`` cuando falta algun campo obligatorio (establecimiento,
    fecha o monto) o el monto no es positivo.
    """
    m_e = _ESTABLECIMIENTO_RE.search(text)
    fecha_hora = _parse_fecha(text, _FECHA_RE)
    monto_cop = _parse_monto(text)
    if not m_e or fecha_hora is None or monto_cop is None:
        return None

    comercio = m_e.group("establecimiento").strip()
    if not comercio:
        return None

    cuotas = _parse_cuotas(text)

    return _build_raw(comercio, monto_cop, fecha_hora, cuotas)
