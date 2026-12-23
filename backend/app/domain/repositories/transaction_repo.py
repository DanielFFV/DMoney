"""
Protocolo del repositorio de transacciones.
El dominio define la interfaz; la infraestructura la implementa.
"""

from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from app.domain.models.transaction import Transaction


class TransactionRepository(Protocol):
    """Interfaz del repositorio de transacciones."""
    
    async def get_by_id(self, id: int, user_id: int) -> Transaction | None:
        ...
    
    async def get_by_gmail_message_id(self, gmail_message_id: str) -> Transaction | None:
        ...
    
    async def get_by_content_hash(self, content_hash: str) -> Transaction | None:
        ...
    
    async def list_by_user(
        self,
        user_id: int,
        *,
        limit: int = 50,
        offset: int = 0,
        categoria_id: int | None = None,
        fecha_desde: datetime | None = None,
        fecha_hasta: datetime | None = None,
    ) -> Sequence[Transaction]:
        ...
    
    async def add(self, transaction: Transaction) -> Transaction:
        ...
    
    async def update(self, transaction: Transaction) -> Transaction:
        ...
    
    async def delete(self, id: int, user_id: int) -> bool:
        ...
    
    async def count_by_user(self, user_id: int) -> int:
        ...