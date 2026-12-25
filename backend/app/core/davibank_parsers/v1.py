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

from app.core.davibank_parsers._common import _build_raw, _parse_cuotas, _parse_fecha, _parse_monto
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


def parse_v1(text: str) -> TransactionRaw | None:
    """Extrae una transaccion Davibank v1 del texto normalizado.

    Devuelve ``None`` cuando falta algun campo obligatorio (comercio, fecha
    o valor) o el monto no es positivo.
    """
    m_c = _COMERCIO_RE.search(text)
    fecha_hora = _parse_fecha(text, _FECHA_RE)
    monto_cop = _parse_monto(text)
    if not m_c or fecha_hora is None or monto_cop is None:
        return None

    comercio = m_c.group("comercio").strip()
    if not comercio:
        return None

    cuotas = _parse_cuotas(text)

    return _build_raw(comercio, monto_cop, fecha_hora, cuotas)
