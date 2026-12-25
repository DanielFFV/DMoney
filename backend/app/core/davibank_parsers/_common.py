"""
Helpers compartidos entre los parsers deterministas de Davibank (v1, v2, ...).

Centraliza la logica duplicada: parseo de monto con separador de miles,
parseo opcional de cuotas, parseo de fecha con manejo de ValueError y
construccion de TransactionRaw con los campos de Gmail vaciados.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime

from app.domain.models.transaction import TransactionRaw

_MONTO_RE = re.compile(r"\$\s*(?P<monto>\d{1,3}(?:\.\d{3})*)", re.IGNORECASE)
_CUOTAS_RE = re.compile(r"cuotas:\s*(?P<cuotas>\d+)", re.IGNORECASE)


def _parse_monto(text: str) -> int | None:
    """Extrae un monto COP con separador de miles (puntos).

    Ejemplos: "$125.000" -> 125000, "$1.250.000" -> 1250000.
    Devuelve None si no hay monto o el resultado es <= 0.
    """
    m = _MONTO_RE.search(text)
    if not m:
        return None
    monto_cop = int(m.group("monto").replace(".", ""))
    return monto_cop if monto_cop > 0 else None


def _parse_cuotas(text: str) -> int | None:
    """Extrae cuotas opcionales.

    Devuelve None si falta el campo, no es un entero valido o es <= 0.
    """
    m = _CUOTAS_RE.search(text)
    if not m:
        return None
    try:
        cuotas = int(m.group("cuotas"))
    except ValueError:
        return None
    return cuotas if cuotas > 0 else None


def _parse_fecha(text: str, pattern: re.Pattern[str]) -> datetime | None:
    """Extrae fecha_hora usando el patron regex indicado.

    Espera grupos nombrados dia, mes, anio, hora, min (y opcionalmente seg).
    Devuelve None si no hay coincidencia o la fecha es invalida (ValueError).
    """
    m = pattern.search(text)
    if not m:
        return None
    try:
        fecha_hora = datetime(
            year=int(m.group("anio")),
            month=int(m.group("mes")),
            day=int(m.group("dia")),
            hour=int(m.group("hora")),
            minute=int(m.group("min")),
            second=int(m.groupdict().get("seg") or 0),
            tzinfo=UTC,
        )
    except ValueError:
        return None
    return fecha_hora


def _build_raw(
    comercio: str,
    monto_cop: int,
    fecha_hora: datetime,
    cuotas: int | None,
) -> TransactionRaw:
    """Construye un TransactionRaw con los campos de Gmail vaciados."""
    return TransactionRaw(
        comercio=comercio,
        monto_cop=monto_cop,
        fecha_hora=fecha_hora,
        cuotas=cuotas,
        gmail_message_id="",
        content_hash="",
    )
