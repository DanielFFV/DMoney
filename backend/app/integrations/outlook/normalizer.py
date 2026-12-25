"""
Normalizador de correos HTML de Outlook/Hotmail.

Extrae el texto legible de un :class:`OutlookMessage`, elimina los píxeles de
rastreo (imágenes 1x1), aplica un límite de tamaño y calcula un hash del
contenido para detectar duplicados.

El flujo es:

1. Eliminar píxeles de rastreo del HTML con una expresión regular.
2. Extraer texto legible con BeautifulSoup.
3. Colapsar espacios en blanco.
4. Truncar si excede ``MAX_TEXT_SIZE_BYTES``.
5. Calcular el hash SHA-256 del texto final (UTF-8).

El contenido de un correo es dato no confiable: se trata como datos, nunca
como instrucciones.
"""

from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass

# beautifulsoup4 no distribuye stubs de tipos oficiales.
from bs4 import BeautifulSoup  # type: ignore[import-untyped]

from app.integrations.outlook.client import OutlookMessage

logger = logging.getLogger(__name__)

# Tamaño máximo del texto extraído, en bytes. Los correos con mucho HTML
# (píxeles de rastreo, CSS embebido, firmas largas) se truncan a este límite
# para evitar procesar cuerpos desproporcionados.
MAX_TEXT_SIZE_BYTES = 100_000

# Un píxel de rastreo es una imagen 1x1 (transparente) que el remitente usa
# para saber si se abrió el correo. Se detectan las etiquetas  cuyo
# width y height valen ambos 1, en cualquier orden de atributos, y se
# eliminan del HTML antes de extraer el texto.
_TRACKING_PIXEL_RE = re.compile(
    r'<img\b[^>]*?\bwidth\s*=\s*["\']?1["\']?[^>]*?\bheight\s*=\s*["\']?1["\']?[^>]*?>'
    r'|<img\b[^>]*?\bheight\s*=\s*["\']?1["\']?[^>]*?\bwidth\s*=\s*["\']?1["\']?>',
    re.IGNORECASE,
)

# Secuencias de espacios en blanco (incluidos saltos de línea) se colapsan
# en un solo espacio.
_WHITESPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class NormalizedEmail:
    """Resultado de la normalización de un correo electrónico."""

    text_content: str
    """Texto legible extraído, ya limpio y (si fuera necesario) truncado."""

    content_hash: str
    """Resumen SHA-256 hexadecimal de ``text_content`` codificado en UTF-8."""

    size_bytes: int
    """Tamaño en bytes (UTF-8) de ``text_content``."""


def _remove_tracking_pixels(html: str) -> str:
    """Elimina las etiquetas  que son píxeles de rastreo 1x1.

    Devuelve una copia del HTML sin las etiquetas de píxel. Las imágenes
    legítimas (distintas de 1x1) se conservan.
    """
    return _TRACKING_PIXEL_RE.sub("", html)


def normalize(message: OutlookMessage) -> NormalizedEmail:
    """Normaliza un mensaje de Outlook extrayendo su texto limpio.

    Args:
        message: mensaje de Outlook. Su ``body`` es HTML.

    Returns:
        :class:`NormalizedEmail` con el texto extraído, su hash SHA-256 y su
        tamaño en bytes.
    """
    html = message.body or ""

    # 1. Eliminar píxeles de rastreo del HTML.
    html = _remove_tracking_pixels(html)

    # 2. Extraer texto legible con BeautifulSoup.
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(separator=" ")

    # 3. Colapsar espacios en blanco.
    text = _WHITESPACE_RE.sub(" ", text).strip()

    # 4. Límite de tamaño (truncar si excede).
    text_bytes = text.encode("utf-8")
    if len(text_bytes) > MAX_TEXT_SIZE_BYTES:
        text = text_bytes[:MAX_TEXT_SIZE_BYTES].decode("utf-8", errors="ignore")
        text_bytes = text.encode("utf-8")

    # 5. Hash del texto final.
    content_hash = hashlib.sha256(text_bytes).hexdigest()

    return NormalizedEmail(
        text_content=text,
        content_hash=content_hash,
        size_bytes=len(text_bytes),
    )
