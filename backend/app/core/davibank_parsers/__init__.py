"""Parsers deterministas de correos Davibank, versionados.

Expone los parsers por version (``parse_v1``, ``parse_v2``, ...). Cada version
tiene su propio formato de texto y se implementa con expresiones regulares
(nunca LLM). El registro que los prueba en orden vive en
``app.integrations.gmail.parser``.
"""

from app.core.davibank_parsers.v1 import parse_v1
from app.core.davibank_parsers.v2 import parse_v2

__all__ = ["parse_v1", "parse_v2"]
