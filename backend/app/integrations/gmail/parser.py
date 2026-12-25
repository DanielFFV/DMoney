"""
Registro de parsers deterministas de Davibank.

Consume el texto ya normalizado de un correo
(:class:`app.integrations.gmail.normalizer.NormalizedEmail`) y produce un
:class:`app.domain.models.transaction.TransactionRaw`.

El registro prueba cada version (v1, v2, ...) hasta que una produce un
resultado, devolviendo ``None`` si ninguna logra extraer una transaccion
valida. Nunca usa LLM.
"""

from __future__ import annotations

from app.core.davibank_parsers.v1 import parse_v1
from app.core.davibank_parsers.v2 import parse_v2
from app.domain.models.transaction import TransactionRaw


def parse_email(text: str, version: str | None = None) -> TransactionRaw | None:
    """Extrae una transaccion cruda de un correo Davibank ya normalizado.

    Args:
        text: texto del correo ya normalizado
            (``NormalizedEmail.text_content``).
        version: version del parser a usar ("v1", "v2"). Si es ``None`` se
            prueban todas las versiones en orden hasta que una tenga exito.

    Returns:
        :class:`TransactionRaw` con los campos extraídos, o ``None`` si
        ninguna version logra extraer una transaccion valida.
    """
    if version is not None:
        parser = {"v1": parse_v1, "v2": parse_v2}.get(version)
        if parser is None:
            return None
        return parser(text)

    # Deteccion automatica: probar cada version hasta que una tenga exito.
    for parser in (parse_v1, parse_v2):
        result = parser(text)
        if result is not None:
            return result
    return None
