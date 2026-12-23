"""
Endpoints de transacciones.
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select

from app.api.dependencies import CurrentUser, get_transaction_repo, pagination_params
from app.domain.models.transaction import Transaction
from app.infrastructure.database.models import CategoryModel, TransactionModel

router = APIRouter()


class TransactionCreate(BaseModel):
    gmail_message_id: str = Field(min_length=1, max_length=255)
    content_hash: str = Field(min_length=1, max_length=64)
    comercio: str = Field(min_length=2, max_length=200)
    monto_cop: int = Field(gt=0, le=100_000_000)
    fecha_hora: datetime
    cuotas: int | None = Field(default=None, ge=1, le=60)
    categoria_id: int | None = None
    
    @field_validator('fecha_hora')
    @classmethod
    def validate_fecha(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("Fecha debe tener timezone")
        return v


class TransactionUpdate(BaseModel):
    comercio: str | None = Field(default=None, min_length=2, max_length=200)
    monto_cop: int | None = Field(default=None, gt=0, le=100_000_000)
    fecha_hora: datetime | None = None
    cuotas: int | None = Field(default=None, ge=1, le=60)
    categoria_id: int | None = None


class TransactionRead(BaseModel):
    id: int
    gmail_message_id: str
    content_hash: str
    comercio: str
    monto_cop: int
    fecha_hora: datetime
    cuotas: int | None
    categoria_id: int | None
    categoria_nombre: str | None = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class TransactionListResponse(BaseModel):
    items: list[TransactionRead]
    total: int
    limit: int
    offset: int


@router.post("", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    data: TransactionCreate,
    current_user: CurrentUser,
    repo=Depends(get_transaction_repo),
):
    # Verificar idempotencia por gmail_message_id
    existing = await repo.get_by_gmail_message_id(data.gmail_message_id)
    if existing:
        raise HTTPException(status_code=409, detail="Transacción ya existe (gmail_message_id)")
    
    # Verificar idempotencia por content_hash
    existing = await repo.get_by_content_hash(data.content_hash)
    if existing:
        raise HTTPException(status_code=409, detail="Transacción ya existe (content_hash)")
    
    # Verificar categoria si se proporciona
    if data.categoria_id is not None:
        stmt = select(CategoryModel).where(
            CategoryModel.id == data.categoria_id,
            (CategoryModel.user_id == current_user.id) | (CategoryModel.es_sistema)
        )
        result = await repo._session.execute(stmt)
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Categoría no válida")
    
    transaction = Transaction(
        id=None,
        user_id=current_user.id,
        gmail_message_id=data.gmail_message_id,
        content_hash=data.content_hash,
        comercio=data.comercio,
        monto_cop=data.monto_cop,
        fecha_hora=data.fecha_hora,
        cuotas=data.cuotas,
        categoria_id=data.categoria_id,
        created_at=datetime.now(),
    )
    
    created = await repo.add(transaction)
    return _to_read(created)


@router.get("", response_model=TransactionListResponse)
async def list_transactions(
    current_user: CurrentUser,
    repo=Depends(get_transaction_repo),
    pagination: dict = Depends(pagination_params),
    categoria_id: int | None = Query(None),
    fecha_desde: datetime | None = Query(None),
    fecha_hasta: datetime | None = Query(None),
):
    items = await repo.list_by_user(
        current_user.id,
        limit=pagination["limit"],
        offset=pagination["offset"],
        categoria_id=categoria_id,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
    )
    
    # Total count
    stmt = select(func.count(TransactionModel.id)).where(TransactionModel.user_id == current_user.id)
    if categoria_id is not None:
        stmt = stmt.where(TransactionModel.categoria_id == categoria_id)
    if fecha_desde is not None:
        stmt = stmt.where(TransactionModel.fecha_hora >= fecha_desde)
    if fecha_hasta is not None:
        stmt = stmt.where(TransactionModel.fecha_hora <= fecha_hasta)
    
    result = await repo._session.execute(stmt)
    total = result.scalar_one()
    
    return TransactionListResponse(
        items=[_to_read(t) for t in items],
        total=total,
        limit=pagination["limit"],
        offset=pagination["offset"],
    )


@router.get("/{transaction_id}", response_model=TransactionRead)
async def get_transaction(
    transaction_id: int,
    current_user: CurrentUser,
    repo=Depends(get_transaction_repo),
):
    transaction = await repo.get_by_id(transaction_id, current_user.id)
    if not transaction:
        raise HTTPException(status_code=404, detail="Transacción no encontrada")
    return _to_read(transaction)


@router.patch("/{transaction_id}", response_model=TransactionRead)
async def update_transaction(
    transaction_id: int,
    data: TransactionUpdate,
    current_user: CurrentUser,
    repo=Depends(get_transaction_repo),
):
    transaction = await repo.get_by_id(transaction_id, current_user.id)
    if not transaction:
        raise HTTPException(status_code=404, detail="Transacción no encontrada")
    
    # Aplicar cambios
    update_data = data.model_dump(exclude_unset=True)
    
    if "categoria_id" in update_data and update_data["categoria_id"] is not None:
        stmt = select(CategoryModel).where(
            CategoryModel.id == update_data["categoria_id"],
            (CategoryModel.user_id == current_user.id) | (CategoryModel.es_sistema)
        )
        result = await repo._session.execute(stmt)
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Categoría no válida")
    
    # Crear nueva instancia con valores actualizados (dataclass frozen)
    updated_transaction = Transaction(
        id=transaction.id,
        user_id=transaction.user_id,
        gmail_message_id=transaction.gmail_message_id,
        content_hash=transaction.content_hash,
        comercio=update_data.get("comercio", transaction.comercio),
        monto_cop=update_data.get("monto_cop", transaction.monto_cop),
        fecha_hora=update_data.get("fecha_hora", transaction.fecha_hora),
        cuotas=update_data.get("cuotas", transaction.cuotas),
        categoria_id=update_data.get("categoria_id", transaction.categoria_id),
        created_at=transaction.created_at,
    )
    
    updated = await repo.update(updated_transaction)
    return _to_read(updated)


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(
    transaction_id: int,
    current_user: CurrentUser,
    repo=Depends(get_transaction_repo),
) -> None:
    deleted = await repo.delete(transaction_id, current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Transacción no encontrada")


def _to_read(transaction: Transaction) -> TransactionRead:
    return TransactionRead(
        id=transaction.id,
        gmail_message_id=transaction.gmail_message_id,
        content_hash=transaction.content_hash,
        comercio=transaction.comercio,
        monto_cop=transaction.monto_cop,
        fecha_hora=transaction.fecha_hora,
        cuotas=transaction.cuotas,
        categoria_id=transaction.categoria_id,
        created_at=transaction.created_at,
    )