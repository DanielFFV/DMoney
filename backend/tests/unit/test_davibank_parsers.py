"""
Tests unitarios para el registro de parsers deterministas de Davibank.

TDD: estos tests definen el contrato del registro de parsers y fallan
antes de la implementacion. Nunca se usan credenciales ni datos reales de
correo; el HTML de Davibank es un fixture anonimizado con datos de prueba.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from app.integrations.gmail.client import GmailMessage
from app.integrations.gmail.normalizer import normalize
from app.integrations.gmail.parser import parse_email

_FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "davibank"

_FIXED_TIME = datetime(2026, 1, 15, 10, 30, 0, tzinfo=UTC)


def _message(body_text: str | None) -> GmailMessage:
    """Construye un GmailMessage minimo con el cuerpo HTML indicado."""
    return GmailMessage(
        message_id="msg1",
        thread_id="thread1",
        snippet="",
        subject="Estado de cuenta",
        sender="alertas@davibank.example",
        received_at=_FIXED_TIME,
        history_id="1",
        body_text=body_text,
    )


def _normalize_html(html: str) -> str:
    """Normaliza un HTML de Davibank devolviendo solo su texto legible."""
    return normalize(_message(html)).text_content


def _read_fixture(name: str) -> str:
    return (_FIXTURES / name).read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# v1
# ---------------------------------------------------------------------------


def test_v1_parser_extracts_all_fields() -> None:
    """El parser v1 extrae comercio, monto, fecha_hora y cuotas del fixture."""
    text = _normalize_html(_read_fixture("v1_email.html"))
    result = parse_email(text, "v1")

    assert result is not None
    assert result.comercio == "EXITO"
    assert result.monto_cop == 125_000
    assert result.cuotas == 1
    assert result.fecha_hora == datetime(2026, 1, 15, 14, 30, tzinfo=UTC)


def test_v1_parser_monto_con_separador_de_miles() -> None:
    """Un monto con puntos de miles (1.250.000) se parsea como entero COP."""
    text = "Comercio: ALMACEN Fecha: 15/01/2026 09:00 Valor: $1.250.000 Cuotas: 1"
    result = parse_email(text, "v1")

    assert result is not None
    assert result.comercio == "ALMACEN"
    assert result.monto_cop == 1_250_000
    assert result.cuotas == 1


def test_v1_parser_sin_cuotas_devuelve_cuotas_none() -> None:
    """Cuotas es opcional; si falta, cuotas es None."""
    text = "Comercio: EXITO Fecha: 15/01/2026 14:30 Valor: $125.000"
    result = parse_email(text, "v1")

    assert result is not None
    assert result.comercio == "EXITO"
    assert result.monto_cop == 125_000
    assert result.cuotas is None


def test_v1_parser_campos_incompletos_devuelve_none() -> None:
    """Falta el monto obligatorio -> None."""
    text = "Comercio: EXITO Fecha: 15/01/2026 14:30"
    result = parse_email(text, "v1")

    assert result is None


# ---------------------------------------------------------------------------
# v2
# ---------------------------------------------------------------------------


def test_v2_parser_extracts_all_fields() -> None:
    """El parser v2 extrae los campos de su formato diferente (ISO fecha)."""
    text = _normalize_html(_read_fixture("v2_email.html"))
    result = parse_email(text, "v2")

    assert result is not None
    assert result.comercio == "EXITO S.A.S."
    assert result.monto_cop == 125_000
    assert result.cuotas == 1
    assert result.fecha_hora == datetime(2026, 1, 15, 14, 30, tzinfo=UTC)


# ---------------------------------------------------------------------------
# Registro (parser.py): seleccion de version y deteccion automatica
# ---------------------------------------------------------------------------


def test_parser_version_desconocida_devuelve_none() -> None:
    """Una version no registrada devuelve None sin lanzar excepcion."""
    text = _normalize_html(_read_fixture("v1_email.html"))
    result = parse_email(text, "v9")

    assert result is None


def test_parser_texto_intraducible_devuelve_none() -> None:
    """Un texto sin campos de Davibank devuelve None."""
    result = parse_email("Hola, este es un correo de promocion.", "v1")

    assert result is None


def test_registro_detecta_v1_automaticamente() -> None:
    """Sin version indicada, el registro prueba v1, v2 y se queda con la que acierte."""
    text = _normalize_html(_read_fixture("v1_email.html"))
    result = parse_email(text)

    assert result is not None
    assert result.comercio == "EXITO"
    assert result.monto_cop == 125_000


def test_registro_detecta_v2_automaticamente() -> None:
    """Sin version indicada, el registro detecta el formato v2."""
    text = _normalize_html(_read_fixture("v2_email.html"))
    result = parse_email(text)

    assert result is not None
    assert result.comercio == "EXITO S.A.S."
    assert result.monto_cop == 125_000


if __name__ == "__main__":
    import pytest

    raise SystemExit(pytest.main([__file__]))
