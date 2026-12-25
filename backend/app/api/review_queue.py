"""
Router de la cola de revisión humana (Task 4.3).

Endpoints para listar, obtener y resolver los ítems de la cola de revisión
humana (:class:`app.models.review_queue.ReviewQueueItem), que consume las
validaciones fallidas de la Tarea 4.1 y los correos no parseables de la Tarea 3.4.

El router es fino: valida la entrada, delega la persistencia en la sesión de BD
y nunca contiene lógica de negocio compleja (esta vive en services/).
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import CurrentUser
from app.infrastructure.database.session import get_session
from app.models.review_queue import (
    RESOLVE_ACTION_APPROVED,
    RESOLVE_ACTION_EDITED,
    RESOLVE_ACTION_REJECTED,
    RESOLVE_ACTIONS,
    REVIEW_STATUSES,
    STATUS_DISMISSED,
    STATUS_PENDING,
    STATUS_RESOLVED,
    ReviewQueueItem,
)

router = APIRouter()

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Schemas de salida/entrada
# ---------------------------------------------------------------------------


class ReviewQueueItemOut(BaseModel):
    """Representación pública de un ítem de la cola de revisión."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    gmail_message_id: str
    content_hash: str
    sender: str
    sender_domain: str | None = None
    reason: str
    status: str
    validation_result: str | None = None
    error_message: str | None = None
    extracted_comercio: str | None = None
    extracted_monto_cop: int | None = None
    extracted_fecha_hora: datetime | None = None
    extracted_cuotas: int | None = None
    resolved_at: datetime | None = None
    resolved_by: int | None = None
    resolved_action: str | None = None
    resolved_comercio: str | None = None
    resolved_monto_cop: int | None = None
    resolved_fecha_hora: datetime | None = None
    resolved_cuotas: int | None = None
    created_at: datetime
    updated_at: datetime


class ReviewQueueListOut(BaseModel):
    """Página de ítems de la cola de revisión."""

    items: list[ReviewQueueItemOut]
    total: int


class ReviewQueueResolveRequest(BaseModel):
    """Solicitud de resolución de un ítem de la cola de revisión."""

    action: str
    comercio: str | None = None
    monto_cop: int | None = None
    fecha_hora: datetime | None = None
    cuotas: int | None = None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get(
    "",
    response_model=ReviewQueueListOut,
    status_code=status.HTTP_200_OK,
    summary="Listar ítems de la cola de revisión humana",
)
async def list_review_queue(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
    status_filter: Annotated[
        str | None,
        Query(
            alias="status",
            description="Filtrar por estado (pending, resolved, dismissed)",
            examples=[STATUS_PENDING],
        ),
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ReviewQueueListOut:
    """Devuelve una página de ítems de la cola de revisión."""
    stmt = select(ReviewQueueItem)
    if status_filter is not None:
        if status_filter not in REVIEW_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Estado no válido: {status_filter}. Use uno de {REVIEW_STATUSES}.",
            )
        stmt = stmt.where(ReviewQueueItem.status == status_filter)

    # Total de ítems (sin paginación) para el paginador del frontend.
    count_stmt = select(func.count(ReviewQueueItem.id))
    if status_filter is not None:
        count_stmt = count_stmt.where(ReviewQueueItem.status == status_filter)
    total = await session.scalar(count_stmt) or 0

    stmt = stmt.order_by(ReviewQueueItem.created_at.desc()).offset(offset).limit(limit)
    result = await session.execute(stmt)
    items = result.scalars().all()

    return ReviewQueueListOut(
        items=[ReviewQueueItemOut.model_validate(i) for i in items],
        total=total,
    )


@router.get(
    "/{item_id}",
    response_model=ReviewQueueItemOut,
    status_code=status.HTTP_200_OK,
    summary="Obtener un ítem de la cola de revisión",
)
async def get_review_queue_item(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
    item_id: Annotated[int, Path(description="Identificador del ítem de revisión")],
) -> ReviewQueueItemOut:
    """Devuelve un único ítem de la cola de revisión."""
    item = await session.get(ReviewQueueItem, item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ítem de revisión {item_id} no encontrado",
        )
    return ReviewQueueItemOut.model_validate(item)


@router.post(
    "/{item_id}/resolve",
    response_model=ReviewQueueItemOut,
    status_code=status.HTTP_200_OK,
    summary="Resolver un ítem de la cola de revisión (humano)",
)
async def resolve_review_queue_item(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
    item_id: Annotated[int, Path(description="Identificador del ítem de revisión")],
    request: ReviewQueueResolveRequest,
) -> ReviewQueueItemOut:
    """Resuelve un ítem de la cola de revisión.

    * ``approved``: acepta los valores extraídos por el pipeline.
    * ``rejected``: descarta el ítem (no se crea transacción).
    * ``edited``: guarda los valores corregidos por el humano.
    """
    item = await session.get(ReviewQueueItem, item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ítem de revisión {item_id} no encontrado",
        )
    if item.status != STATUS_PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ítem ya está {item.status}; solo se pueden resolver ítems pendientes",
        )

    if request.action not in RESOLVE_ACTIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Acción no válida: {request.action}. Use una de {RESOLVE_ACTIONS}.",
        )

    now = datetime.now(UTC)
    item.status = (
        STATUS_RESOLVED if request.action != RESOLVE_ACTION_REJECTED else STATUS_DISMISSED
    )
    item.resolved_at = now
    item.resolved_by = current_user.id
    item.resolved_action = request.action

    if request.action == RESOLVE_ACTION_EDITED:
        if request.comercio is not None:
            item.resolved_comercio = request.comercio.strip()
        if request.monto_cop is not None:
            item.resolved_monto_cop = request.monto_cop
        if request.fecha_hora is not None:
            item.resolved_fecha_hora = request.fecha_hora
        if request.cuotas is not None:
            item.resolved_cuotas = request.cuotas
    elif request.action == RESOLVE_ACTION_APPROVED:
        # Aprobado: el humano acepta los valores extraídos por el pipeline.
        item.resolved_comercio = item.extracted_comercio
        item.resolved_monto_cop = item.extracted_monto_cop
        item.resolved_fecha_hora = item.extracted_fecha_hora
        item.resolved_cuotas = item.extracted_cuotas
    # rejected -> no hay valores resueltos.

    await session.flush()
    # ``flush`` expira los atributos del instancia (incluido ``updated_at``
    # con ``server_default``), así que se recarga para poder serializarlo
    # sin disparar una carga lenta en el contexto async.
    await session.refresh(item)
    logger.info(
        "Ítem de revisión %s resuelto por usuario %s con acción %s",
        item_id,
        current_user.id,
        request.action,
    )
    return ReviewQueueItemOut.model_validate(item)
