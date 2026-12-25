"""
Tests unitarios para app.integrations.gmail.normalizer.

TDD: estos tests definen el contrato del normalizador de correos y fallan
antes de la implementación. Nunca se usan credenciales ni datos reales de
correo; el HTML de Davibank es un fixture anonimizado con datos de prueba.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.integrations.gmail.client import GmailMessage
from app.integrations.gmail.normalizer import (
    NormalizedEmail,
    normalize,
)

_FIXED_TIME = datetime(2026, 1, 15, 10, 30, 0, tzinfo=UTC)

# HTML anonimizado al estilo de un estado de cuenta Davibank. Contiene un
# píxel de rastreo 1x1, una imagen legítima (logo), tablas y texto.
_DAVIBANK_HTML = """\
<html>
  <body>
    <div class="banner">Davibank - Estado de cuenta</div>
    <img src="https://track.davibank.example/open?id=msg-001"
         width="1" height="1" style="display:none">
    <p>Estimado cliente,</p>
    <p>Su estado de cuenta del mes de enero est\u00e1 disponible.</p>
    <table>
      <tr><td>Fecha</td><td>Concepto</td><td>Valor</td></tr>
      <tr><td>15/01/2026</td><td>Pago n\u00f3mina</td><td>$4.500.000</td></tr>
    </table>
    <img src="https://logo.davibank.example/logo.png" width="100" height="40">
    <footer>Gracias por ser cliente Davibank.</footer>
  </body>
</html>
"""


def _message(body_text: str | None, **extra: object) -> GmailMessage:
    """Construye un GmailMessage m\u00ednimo con el cuerpo indicado."""
    return GmailMessage(
        message_id="msg1",
        thread_id="thread1",
        snippet="",
        subject="Estado de cuenta",
        sender="alertas@davibank.example",
        received_at=_FIXED_TIME,
        history_id="1",
        body_text=body_text,
        **extra,  # type: ignore[arg-type]
    )


# ---------------------------------------------------------------------------
# NormalizedEmail
# ---------------------------------------------------------------------------


def test_normalized_email_fields() -> None:
    """NormalizedEmail expone text_content, content_hash y size_bytes."""
    result = NormalizedEmail(text_content="hola", content_hash="abc", size_bytes=4)
    assert result.text_content == "hola"
    assert result.content_hash == "abc"
    assert result.size_bytes == 4


# ---------------------------------------------------------------------------
# Texto extraído del HTML
# ---------------------------------------------------------------------------


def test_extracts_plain_text_from_html() -> None:
    """normalize quita las etiquetas HTML y devuelve s\u00f3lo el texto legible."""
    result = normalize(_message("<p>Hola <b>mundo</b></p>"))

    assert result.text_content == "Hola mundo"


def test_collapses_whitespace() -> None:
    """normalize colapsa saltos de l\u00ednea y m\u00faltiples espacios en uno."""
    result = normalize(_message("<p>L\u00ednea 1</p>\n\n\n<p>   L\u00ednea   2   </p>"))

    assert result.text_content == "Línea 1 Línea 2"


def test_plain_text_body_passes_through() -> None:
    """Un cuerpo ya en texto plano se devuelve limpio (sin etiquetas HTML)."""
    result = normalize(_message("Texto plano sin etiquetas."))

    assert result.text_content == "Texto plano sin etiquetas."


# ---------------------------------------------------------------------------
# Píxeles de rastreo
# ---------------------------------------------------------------------------


def test_removes_tracking_pixel_1x1() -> None:
    """Se elimina el píxel de rastreo 1x1 (width=1, height=1)."""
    html = (
        "Texto antes "
        '<img src="https://track.example/pixel?id=123" width="1" height="1">'
        " texto despu\u00e9s"
    )
    result = normalize(_message(html))

    assert "track.example" not in result.text_content
    assert result.text_content == "Texto antes texto después"


def test_removes_tracking_pixel_attributes_in_any_order() -> None:
    """El píxel se elimina aunque height vaya antes que width."""
    html = 'Inicio <img height="1" width="1" src="https://track.example/pixel"> fin'
    result = normalize(_message(html))

    assert "track.example" not in result.text_content
    assert result.text_content == "Inicio fin"


def test_keeps_legitimate_images() -> None:
    """No se eliminan imgenes que no son 1x1 (p. ej. un logo)."""
    result = normalize(_message(_DAVIBANK_HTML))

    # El logo 100x40 se conserva (no aporta texto, pero no se elimina como
    # píxel). El texto del estado de cuenta s\u00ed se extrae.
    assert "Davibank - Estado de cuenta" in result.text_content
    assert "Su estado de cuenta del mes de enero est\u00e1 disponible" in result.text_content
    assert "Pago n\u00f3mina" in result.text_content
    assert "$4.500.000" in result.text_content
    assert "Gracias por ser cliente Davibank" in result.text_content


# ---------------------------------------------------------------------------
# Hash y tama\u00f1o
# ---------------------------------------------------------------------------


def test_content_hash_is_sha256_hex() -> None:
    """content_hash es un resumen SHA-256 (64 car\u00e1cteres hexadecimales)."""
    result = normalize(_message("contenido de prueba"))

    assert len(result.content_hash) == 64
    assert all(c in "0123456789abcdef" for c in result.content_hash)


def test_content_hash_is_deterministic() -> None:
    """El mismo cuerpo produce siempre el mismo hash."""
    h1 = normalize(_message("mismo cuerpo")).content_hash
    h2 = normalize(_message("mismo cuerpo")).content_hash
    assert h1 == h2


def test_content_hash_changes_when_content_changes() -> None:
    """Cuerpos diferentes producen hashes diferentes."""
    h1 = normalize(_message("cuerpo A")).content_hash
    h2 = normalize(_message("cuerpo B")).content_hash
    assert h1 != h2


def test_size_bytes_matches_text_encoding() -> None:
    """size_bytes equivale al tama\u00f1o en bytes (UTF-8) de text_content."""
    result = normalize(_message("Hola mundo"))

    assert result.size_bytes == len(result.text_content.encode("utf-8"))


def test_none_body_returns_empty_result() -> None:
    """Un cuerpo None produce texto vac\u00edo, hash del vac\u00edo y tama\u00f1o 0."""
    result = normalize(_message(None))

    assert result.text_content == ""
    assert result.size_bytes == 0
    assert result.content_hash == __import__("hashlib").sha256(b"").hexdigest()


def test_empty_body_returns_empty_result() -> None:
    """Un cuerpo vac\u00edo produce texto vac\u00edo y tama\u00f1o 0."""
    result = normalize(_message(""))

    assert result.text_content == ""
    assert result.size_bytes == 0


# ---------------------------------------------------------------------------
# L\u00edmite de tama\u00f1o
# ---------------------------------------------------------------------------


def test_applies_size_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    """Se trunca el texto cuando excede MAX_TEXT_SIZE_BYTES."""
    import app.integrations.gmail.normalizer as normalizer_module

    monkeypatch.setattr(normalizer_module, "MAX_TEXT_SIZE_BYTES", 20)

    resultado = normalize(_message("Este es un cuerpo de prueba bastante largo"))

    assert resultado.size_bytes <= 20
    assert len(resultado.text_content.encode("utf-8")) <= 20
    # El hash se calcula sobre el texto ya truncado.
    import hashlib

    assert (
        resultado.content_hash == hashlib.sha256(resultado.text_content.encode("utf-8")).hexdigest()
    )


def test_no_truncation_when_under_limit() -> None:
    """Si el cuerpo est\u00e1 por debajo del l\u00edmite no se trunca."""
    resultado = normalize(_message("cuerpo corto"))

    assert resultado.size_bytes == len(b"cuerpo corto")
    assert resultado.text_content == "cuerpo corto"


# ---------------------------------------------------------------------------
# Fixture realista de Davibank (anonimizado)
# ---------------------------------------------------------------------------


def test_davibank_html_fixture() -> None:
    """normalize extrae el texto de un HTML realista de Davibank anonimizado."""
    resultado = normalize(_message(_DAVIBANK_HTML))

    assert "Davibank - Estado de cuenta" in resultado.text_content
    assert "Estimado cliente" in resultado.text_content
    assert "Su estado de cuenta del mes de enero est\u00e1 disponible" in resultado.text_content
    assert "Fecha" in resultado.text_content
    assert "Concepto" in resultado.text_content
    assert "Valor" in resultado.text_content
    assert "15/01/2026" in resultado.text_content
    assert "Pago n\u00f3mina" in resultado.text_content
    assert "$4.500.000" in resultado.text_content
    # El píxel de rastreo (track.davibank.example) no aparece en el texto.
    assert "track.davibank.example" not in resultado.text_content
    assert resultado.size_bytes > 0
    assert len(resultado.content_hash) == 64


if __name__ == "__main__":
    pytest.main([__file__])
