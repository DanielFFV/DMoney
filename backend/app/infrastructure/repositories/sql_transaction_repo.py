"""
Implementación SQLAlchemy del repositorio de transacciones.
"""

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.models.transaction import Transaction
from app.infrastructure.database.models import TransactionModel


class SqlTransactionRepository:
    """Implementación SQLAlchemy del protocolo TransactionRepository."""
    
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
    
    async def get_by_id(self, id: int, user_id: int) -> Transaction | None:
        stmt = select(TransactionModel).where(
            TransactionModel.id == id,
            TransactionModel.user_id == user_id
        ).options(selectinload(TransactionModel.categoria))
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None
    
    async def get_by_gmail_message_id(self, gmail_message_id: str) -> Transaction | None:
        stmt = select(TransactionModel).where(
            TransactionModel.gmail_message_id == gmail_message_id
        ).options(selectinload(TransactionModel.categoria))
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None
    
    async def get_by_content_hash(self, content_hash: str) -> Transaction | None:
        stmt = select(TransactionModel).where(
            TransactionModel.content_hash == content_hash
        ).options(selectinload(TransactionModel.categoria))
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None
    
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
        stmt = select(TransactionModel).where(
            TransactionModel.user_id == user_id
        ).options(selectinload(TransactionModel.categoria))
        
        if categoria_id is not None:
            stmt = stmt.where(TransactionModel.categoria_id == categoria_id)
        if fecha_desde is not None:
            stmt = stmt.where(TransactionModel.fecha_hora >= fecha_desde)
        if fecha_hasta is not None:
            stmt = stmt.where(TransactionModel.fecha_hora <= fecha_hasta)
        
        stmt = stmt.order_by(TransactionModel.fecha_hora.desc()).limit(limit).offset(offset)
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        return [self._to_domain(m) for m in models]
    
    async def add(self, transaction: Transaction) -> Transaction:
        model = TransactionModel(
            user_id=transaction.user_id,
            gmail_message_id=transaction.gmail_message_id,
            content_hash=transaction.content_hash,
            comercio=transaction.comercio,
            monto_cop=transaction.monto_cop,
            fecha_hora=transaction.fecha_hora,
            cuotas=transaction.cuotas,
            categoria_id=transaction.categoria_id,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_domain(model)
    
    async def update(self, transaction: Transaction) -> Transaction:
        stmt = select(TransactionModel).where(
            TransactionModel.id == transaction.id,
            TransactionModel.user_id == transaction.user_id
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"Transacción {transaction.id} no encontrada")
        
        model.comercio = transaction.comercio
        model.monto_cop = transaction.monto_cop
        model.fecha_hora = transaction.fecha_hora
        model.cuotas = transaction.cuotas
        model.categoria_id = transaction.categoria_id
        
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_domain(model)
    
    async def delete(self, id: int, user_id: int) -> bool:
        stmt = delete(TransactionModel).where(
            TransactionModel.id == id,
            TransactionModel.user_id == user_id
        )
        result = await self._session.execute(stmt)
        return result.rowcount > 0
    
    async def count_by_user(self, user_id: int) -> int:
        stmt = select(func.count(TransactionModel.id)).where(
            TransactionModel.user_id == user_id
        )
        result = await self._session.execute(stmt)
        return result.scalar_one()
    
    def _to_domain(self, model: TransactionModel) -> Transaction:
        return Transaction(
            id=model.id,
            user_id=model.user_id,
            gmail_message_id=model.gmail_message_id,
            content_hash=model.content_hash,
            comercio=model.comercio,
            monto_cop=model.monto_cop,
            fecha_hora=model.fecha_hora,
            cuotas=model.cuotas,
            categoria_id=model.categoria_id,
            created_at=model.created_at,
        )