"""
Tests de integración para la API de la cola de revisión humana (Task 4.3).

Cubre los endpoints de listar, obtener y resolver ítems de
:class:`app.models.review_queue.ReviewQueueItem`.

Los ítems se insertan directamente en la sesión de prueba (simulando que el
pipeline de ingesta o la Tarea 4.1 los encoló) y se verifican a través de la
API HTTP autenticada. Nunca se usan credenciales reales.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.review_queue import (
    REASON_LLM_VALIDATION_FAILED,
    REASON_PARSER_FAILED,
    RESOLVE_ACTION_APPROVED,
    RESOLVE_ACTION_EDITED,
    RESOLVE_ACTION_REJECTED,
    STATUS_DISMISSED,
    STATUS_PENDING,
    STATUS_RESOLVED,
    ReviewQueueItem,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _insert_item(session: AsyncSession, **overrides) -> ReviewQueueItem:
    """Inserta un ítem de revisión y lo devuelve con su id asignado."""
    data = dict(
        gmail_message_id=str(uuid4()),
        content_hash="abc123",
        sender="alertas@davibank.example",
        sender_domain="davibank.example",
        reason=REASON_PARSER_FAILED,
        status=STATUS_PENDING,
        validation_result="queued",
        error_message="deterministic parser failed",
        extracted_comercio="EXITO",
        extracted_monto_cop=125000,
    )
    data.update(overrides)
    item = ReviewQueueItem(**data)
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return item


# ---------------------------------------------------------------------------
# Listado
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_review_queue_empty(client: AsyncClient, auth_headers: dict):
    """Cola vacía devuelve lista vacía y requiere autenticación."""
    response = await client.get("/api/v1/review_queue", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_list_review_queue_requires_auth(client: AsyncClient):
    """Sin token de autenticación devuelve 401."""
    response = await client.get("/api/v1/review_queue")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_review_queue_returns_items(
    client: AsyncClient, auth_headers: dict, session: AsyncSession
):
    """Listado devuelve los ítems en cola con paginación."""
    await _insert_item(session, gmail_message_id="msg-1", status=STATUS_PENDING)
    await _insert_item(
        session,
        gmail_message_id="msg-2",
        status=STATUS_RESOLVED,
        reason=REASON_LLM_VALIDATION_FAILED,
    )

    response = await client.get("/api/v1/review_queue", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2
    ids = {item["id"] for item in data["items"]}
    assert ids == {1, 2}


@pytest.mark.asyncio
async def test_list_review_queue_filters_by_status(
    client: AsyncClient, auth_headers: dict, session: AsyncSession
):
    """Filtro por estado devuelve solo ítems del estado indicado."""
    await _insert_item(session, gmail_message_id="msg-p", status=STATUS_PENDING)
    await _insert_item(session, gmail_message_id="msg-r", status=STATUS_RESOLVED)

    response = await client.get(
        "/api/v1/review_queue?status=pending", headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["status"] == STATUS_PENDING


# ---------------------------------------------------------------------------
# Obtener uno
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_review_queue_item(client: AsyncClient, auth_headers: dict,
                                     session: AsyncSession):
    """Obtener un ítem existente devuelve sus datos."""
    item = await _insert_item(session)

    response = await client.get(f"/api/v1/review_queue/{item.id}",
                                headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == item.id
    assert data["gmail_message_id"] == item.gmail_message_id
    assert data["status"] == STATUS_PENDING
    assert data["extracted_comercio"] == "EXITO"
    assert data["extracted_monto_cop"] == 125000


@pytest.mark.asyncio
async def test_get_review_queue_item_not_found(client: AsyncClient,
                                                auth_headers: dict):
    """Ítem inexistente devuelve 404."""
    response = await client.get("/api/v1/review_queue/99999",
                                headers=auth_headers)
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Resolver
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_resolve_approved(client: AsyncClient, auth_headers: dict,
                                session: AsyncSession):
    """Aprobar un ítem lo marca resuelto conservando valores extraídos."""
    item = await _insert_item(session)

    response = await client.post(
        f"/api/v1/review_queue/{item.id}/resolve",
        json={"action": "approved"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == STATUS_RESOLVED
    assert data["resolved_action"] == RESOLVE_ACTION_APPROVED
    assert data["resolved_by"] is not None
    assert data["resolved_at"] is not None
    # Aprobado conserva los valores extraídos.
    assert data["resolved_comercio"] == "EXITO"
    assert data["resolved_monto_cop"] == 125000


@pytest.mark.asyncio
async def test_resolve_edited_guarda_valores_corregidos(
    client: AsyncClient, auth_headers: dict, session: AsyncSession
):
    """Editar guarda los valores corregidos por el humano."""
    item = await _insert_item(session)

    response = await client.post(
        f"/api/v1/review_queue/{item.id}/resolve",
        json={
            "action": "edited",
            "comercio": "CARULLA",
            "monto_cop": 84500,
            "cuotas": 2,
        },
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == STATUS_RESOLVED
    assert data["resolved_action"] == RESOLVE_ACTION_EDITED
    assert data["resolved_comercio"] == "CARULLA"
    assert data["resolved_monto_cop"] == 84500
    assert data["resolved_cuotas"] == 2


@pytest.mark.asyncio
async def test_resolve_rejected_marca_descartado(
    client: AsyncClient, auth_headers: dict, session: AsyncSession
):
    """Rechazar un ítem lo descarta (no se crea transacción)."""
    item = await _insert_item(session)

    response = await client.post(
        f"/api/v1/review_queue/{item.id}/resolve",
        json={"action": "rejected"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == STATUS_DISMISSED
    assert data["resolved_action"] == RESOLVE_ACTION_REJECTED


@pytest.mark.asyncio
async def test_resolve_requires_auth(client: AsyncClient, session: AsyncSession):
    """Resolver sin autenticación devuelve 401."""
    item = await _insert_item(session)
    response = await client.post(
        f"/api/v1/review_queue/{item.id}/resolve",
        json={"action": "approved"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_resolve_no_pendiente_rechazado(
    client: AsyncClient, auth_headers: dict, session: AsyncSession
):
    """No se puede resolver un ítem que ya está resuelto/descartado."""
    item = await _insert_item(session, status=STATUS_RESOLVED)

    response = await client.post(
        f"/api/v1/review_queue/{item.id}/resolve",
        json={"action": "approved"},
        headers=auth_headers,
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_resolve_accion_invalida(
    client: AsyncClient, auth_headers: dict, session: AsyncSession
):
    """Acción de resolución inválida devuelve 400."""
    item = await _insert_item(session)

    response = await client.post(
        f"/api/v1/review_queue/{item.id}/resolve",
        json={"action": "borrar"},
        headers=auth_headers,
    )
    assert response.status_code == 400
