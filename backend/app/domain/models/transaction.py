"""
Modelos de dominio para transacciones.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Transaction:
    """Transacción de dominio (entidad pura)."""
    id: int | None
    user_id: int
    gmail_message_id: str
    content_hash: str
    comercio: str
    monto_cop: int
    fecha_hora: datetime
    cuotas: int | None
    categoria_id: int | None
    created_at: datetime
    
    def __post_init__(self):
        if self.monto_cop <= 0:
            raise ValueError("Monto debe ser positivo")
        if not self.comercio or len(self.comercio.strip()) < 2:
            raise ValueError("Comercio inválido")


@dataclass(frozen=True, slots=True)
class TransactionRaw:
    """Datos crudos extraídos del correo (antes de enriquecer)."""
    comercio: str
    monto_cop: int
    fecha_hora: datetime
    cuotas: int | None
    gmail_message_id: str
    content_hash: str
    
    def __post_init__(self):
        if self.monto_cop <= 0:
            raise ValueError("Monto debe ser positivo")