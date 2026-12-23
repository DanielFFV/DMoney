---
name: davibank-email-formats
description: Cómo leer, versionar y probar los correos de notificación de compras de Davibank. Úsala al agregar o corregir un parser de correo.
---
# Formatos de correo de Davibank

## Remitentes permitidos

Variable de entorno `DAVIBANK_SENDERS` (no escribir direcciones en el código):
```
DAVIBANK_SENDERS=notificaciones@davivienda.com,alertas@davivienda.com,tarjetas@davivienda.com
```

Verificación obligatoria: `Authentication-Results` con SPF, DKIM o DMARC en `pass`.

## Estructura de parser versionado

```
backend/integrations/davibank/parsers/
├── v1/
│   ├── __init__.py
│   ├── parser.py          # class DavibankParserV1
│   └── fixtures/
│       ├── purchase_standard_01.html
│       ├── purchase_standard_02.html
│       └── purchase_installments_01.html
├── v2/
│   ├── __init__.py
│   ├── parser.py
│   └── fixtures/
└── factory.py             # get_parser(version) -> Parser
```

## Contrato del parser

```python
# backend/integrations/davibank/parsers/base.py
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass(frozen=True)
class TransactionRaw:
    comercio: str
    monto_cop: int              # Entero COP, sin separadores
    fecha_hora: datetime        # ISO 8601 aware (timezone)
    cuotas: Optional[int] = None  # None = pago de contado
    gmail_message_id: str = ""
    content_hash: str = ""

class DavibankParserBase:
    version: int
    
    def can_parse(self, html_content: str) -> bool:
        """Retorna True si este parser reconoce el formato."""
        raise NotImplementedError
    
    def parse(self, html_content: str, gmail_message_id: str) -> TransactionRaw:
        """Extrae transacción. Lanza ValueError si no puede parsear."""
        raise NotImplementedError
```

## Parser V1 (ejemplo - formato conocido 2024)

```python
# backend/integrations/davibank/parsers/v1/parser.py
import re
from datetime import datetime
from .base import DavibankParserBase, TransactionRaw

class DavibankParserV1(DavibankParserBase):
    version = 1
    
    # Patrones para formato HTML típico Davibank 2024
    COMERCIO_PATTERN = re.compile(r'Comercio[:\s]*([^\n\r<]+)', re.IGNORECASE)
    MONTO_PATTERN = re.compile(r'Valor[:\s]*\$?([\d.,]+)', re.IGNORECASE)
    FECHA_PATTERN = re.compile(r'Fecha[:\s]*(\d{1,2}/\d{1,2}/\d{4}\s+\d{1,2}:\d{2})', re.IGNORECASE)
    CUOTAS_PATTERN = re.compile(r'Cuotas[:\s]*(\d+)', re.IGNORECASE)
    
    def can_parse(self, html_content: str) -> bool:
        return "Davivienda" in html_content and "Notificación de compra" in html_content
    
    def parse(self, html_content: str, gmail_message_id: str) -> TransactionRaw:
        # HTML a texto simple
        text = self._html_to_text(html_content)
        
        comercio_match = self.COMERCIO_PATTERN.search(text)
        monto_match = self.MONTO_PATTERN.search(text)
        fecha_match = self.FECHA_PATTERN.search(text)
        cuotas_match = self.CUOTAS_PATTERN.search(text)
        
        if not all([comercio_match, monto_match, fecha_match]):
            raise ValueError("Formato no reconocido por parser V1")
        
        comercio = comercio_match.group(1).strip()
        monto_str = monto_match.group(1).replace('.', '').replace(',', '')
        monto_cop = int(monto_str)
        fecha_hora = datetime.strptime(fecha_match.group(1), "%d/%m/%Y %H:%M")
        cuotas = int(cuotas_match.group(1)) if cuotas_match else None
        
        return TransactionRaw(
            comercio=comercio,
            monto_cop=monto_cop,
            fecha_hora=fecha_hora,
            cuotas=cuotas,
            gmail_message_id=gmail_message_id,
            content_hash=self._hash_content(html_content)
        )
    
    def _html_to_text(self, html: str) -> str:
        # Quitar scripts, styles, tracking pixels, links
        # Usar BeautifulSoup o regex simple
        pass
    
    def _hash_content(self, html: str) -> str:
        import hashlib
        return hashlib.sha256(html.encode()).hexdigest()[:16]
```

## Agregar un nuevo parser (checklist)

1. **Fixture anonimizado**: Guardar correo real en `fixtures/` SIN nombres, números de tarjeta, emails personales. Solo comercio, monto, fecha, cuotas.
2. **Test que falla**: `tests/test_davibank_parser.py` - test para el nuevo fixture.
3. **Implementar parser**: Regex o selectores CSS (BeautifulSoup). **Sin red, sin LLM**.
4. **Registrar en factory**: `factory.py` agrega nueva versión.
5. **Confirmar regresión**: Todos los fixtures anteriores siguen pasando.

## Fixtures de prueba (anonimizados)

```
tests/fixtures/davibank/
├── v1_purchase_standard_01.html      # Compra simple contado
├── v1_purchase_installments_01.html  # Compra a cuotas
├── v1_purchase_online_01.html        # Compra e-commerce
├── v2_purchase_new_format_01.html    # Nuevo formato 2025
└── README.md                         # Descripción de cada fixture
```

## Nunca

- Registrar el cuerpo del correo en logs (solo `gmail_message_id`, `content_hash`, resultado).
- Confiar en un correo sin SPF, DKIM o DMARC en `pass`.
- Hardcodear remitentes en el código.
- Usar LLM en el parser determinista.