"""
Tests de integración para el pipeline de ingesta de correo (Tarea 3.5).

Prueba el servicio ``EmailIngestionService`` con un cliente de Gmail
simulado y una base de datos real en memoria. Cubre:

* Ingesta exitosa end-to-end (sync → verify → normalize → parse → save → log).
* Deduplicación idempotente por ``gmail_message_id`` y ``content_hash``.
- Correo no parseable se encola para fallback con LLM (Sprint 4).
* Remitente no autorizado se rechaza y se registra como fallido.
* El cuerpo del correo nunca se escribe en el log de ingesta.

Nunca se usan credenciales reales ni se llama a la API de Gmail.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.repositories.transaction_repo import TransactionRepository
from app.infrastructure.database.models import UserModel
from app.infrastructure.repositories.sql_transaction_repo import SqlTransactionRepository
from app.integrations.gmail.client import GmailClient, GmailMessage
from app.integrations.gmail.queue import EmailQueue
from app.services.email_ingestion_service import EmailIngestionService

# ---------------------------------------------------------------------------
# Cliente de Gmail simulado
# ---------------------------------------------------------------------------


class _FakeGmailClient(GmailClient):
    """Sustituto de prueba de GmailClient que devuelve mensajes precargados.

    Reproduce el comportamiento del cliente real: si ``since_history_id`` es
    ``None`` no hay sincronización incremental posible y devuelve una lista
    vacía.
    """

    def __init__(self, messages: list[GmailMessage]) -> None:
        self._messages = list(messages)
        self.sync_calls: list[str | None] = []
        self._latest_history_id: str | None = "100"

    def sync_emails(self, since_history_id: str | None) -> list[GmailMessage]:
        self.sync_calls.append(since_history_id)
        if since_history_id is None:
            return []
        return list(self._messages)


# ---------------------------------------------------------------------------
# Fixtures de mensajes Gmail
# ---------------------------------------------------------------------------

_FIXED_TIME = datetime(2026, 1, 15, 10, 30, 0, tzinfo=UTC)

_ALLOWED_SENDERS = ["alertas@davibank.example", "notificaciones@davibank.example"]

# Cuerpo de texto plano con formato Davibank v1 (parseable por el parser
# determinista). El normalizador lo recibe directamente (sin etiquetas HTML).
_DAVIBANK_V1_BODY = """\
Comercio: EXITO
Fecha: 15/01/2026 14:30
Valor: $125.000
Cuotas: 1
"""

# Cuerpo que no coincide con ningún formato de parser conocido.
_UNPARSEABLE_BODY = "Este es un correo personal sin estructura de transacción."


def _gmail_message(
    message_id: str,
    sender: str,
    body_text: str,
    received_at: datetime = _FIXED_TIME,
    thread_id: str | None = None,
    auth_results: str | None = "spf=pass",
) -> GmailMessage:
    """Construye un GmailMessage mínimo para pruebas."""
    headers: dict[str, str] = {}
    if auth_results is not None:
        headers["authentication-results"] = auth_results
    return GmailMessage(
        message_id=message_id,
        thread_id=thread_id or f"thread-{message_id}",
        snippet=body_text[:60],
        subject="Estado de cuenta Davibank",
        sender=sender,
        received_at=received_at,
        history_id="1",
        body_text=body_text,
        headers=headers,
    )


# ---------------------------------------------------------------------------
# Pruebas de integración
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_ingest_success_saves_transaction_and_logs(
    session: AsyncSession, test_user: UserModel
) -> None:
    """Ingesta exitosa: se guarda la transacción y se registra el log."""
    gmail_client = _FakeGmailClient(
        [
            _gmail_message(
                message_id="msg-001",
                sender="alertas@davibank.example",
                body_text=_DAVIBANK_V1_BODY,
            )
        ]
    )
    repo: TransactionRepository = SqlTransactionRepository(session)
    queue = EmailQueue()
    service = EmailIngestionService(
        gmail_client=gmail_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        queue=queue,
        user_id=test_user.id,
    )

    stats = await service.ingest_new_emails(since_history_id="1")

    assert stats["synced"] == 1
    assert stats["verified"] == 1
    assert stats["parsed"] == 1
    assert stats["saved"] == 1
    assert stats["skipped_duplicate"] == 0
    assert stats["queued_for_llm"] == 0
    assert stats["failed_verification"] == 0

    # La transacción se guardó con los datos parseados.
    tx = await repo.get_by_gmail_message_id("msg-001")
    assert tx is not None
    assert tx.comercio == "EXITO"
    assert tx.monto_cop == 125000
    assert tx.cuotas == 1
    assert tx.user_id == test_user.id

    # La cola de LLM queda vacía (no hizo falta fallback).
    assert queue.is_empty()


@pytest.mark.asyncio
async def test_ingest_duplicate_gmail_message_id_is_skipped(
    session: AsyncSession, test_user: UserModel
) -> None:
    """Mismo gmail_message_id se procesa una sola vez (idempotencia)."""
    msg = _gmail_message(
        message_id="msg-dup",
        sender="alertas@davibank.example",
        body_text=_DAVIBANK_V1_BODY,
    )
    gmail_client = _FakeGmailClient([msg])
    repo: TransactionRepository = SqlTransactionRepository(session)
    queue = EmailQueue()
    service = EmailIngestionService(
        gmail_client=gmail_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        queue=queue,
        user_id=test_user.id,
    )

    # Primera pasada: guarda la transacción.
    stats1 = await service.ingest_new_emails(since_history_id="1")
    assert stats1["saved"] == 1

    # Segunda pasada con el mismo mensaje: se salta como duplicado.
    stats2 = await service.ingest_new_emails(since_history_id="1")
    assert stats2["saved"] == 0
    assert stats2["skipped_duplicate"] == 1

    # Sigue habiendo una sola transacción.
    all_tx = await repo.list_by_user(test_user.id)
    assert len(all_tx) == 1


@pytest.mark.asyncio
async def test_ingest_duplicate_content_hash_is_skipped(
    session: AsyncSession, test_user: UserModel
) -> None:
    """Mismo content_hash con gmail_message_id diferente se salta."""
    body = _DAVIBANK_V1_BODY
    gmail_client = _FakeGmailClient(
        [
            _gmail_message(
                message_id="msg-hash-1",
                sender="alertas@davibank.example",
                body_text=body,
            ),
            _gmail_message(
                message_id="msg-hash-2",
                sender="alertas@davibank.example",
                body_text=body,
            ),
        ]
    )
    repo: TransactionRepository = SqlTransactionRepository(session)
    queue = EmailQueue()
    service = EmailIngestionService(
        gmail_client=gmail_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        queue=queue,
        user_id=test_user.id,
    )

    stats = await service.ingest_new_emails(since_history_id="1")

    assert stats["saved"] == 1
    assert stats["skipped_duplicate"] == 1

    all_tx = await repo.list_by_user(test_user.id)
    assert len(all_tx) == 1


@pytest.mark.asyncio
async def test_ingest_unparseable_email_is_queued_for_llm(
    session: AsyncSession, test_user: UserModel
) -> None:
    """Correo que no coincide con ningún parser se encola para LLM (Sprint 4)."""
    gmail_client = _FakeGmailClient(
        [
            _gmail_message(
                message_id="msg-unparseable",
                sender="alertas@davibank.example",
                body_text=_UNPARSEABLE_BODY,
            )
        ]
    )
    repo: TransactionRepository = SqlTransactionRepository(session)
    queue = EmailQueue()
    service = EmailIngestionService(
        gmail_client=gmail_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        queue=queue,
        user_id=test_user.id,
    )

    stats = await service.ingest_new_emails(since_history_id="1")

    assert stats["saved"] == 0
    assert stats["parsed"] == 0
    assert stats["queued_for_llm"] == 1

    # La transacción no se guardó.
    tx = await repo.get_by_gmail_message_id("msg-unparseable")
    assert tx is None

    # El correo está en la cola de LLM.
    assert len(queue) == 1
    queued = queue.dequeue()
    assert queued is not None
    assert queued.gmail_message_id == "msg-unparseable"
    assert queued.sender == "alertas@davibank.example"


@pytest.mark.asyncio
async def test_ingest_unauthorized_sender_is_rejected(
    session: AsyncSession, test_user: UserModel
) -> None:
    """Remitente fuera de la lista de permitidos se rechaza y no se guarda."""
    gmail_client = _FakeGmailClient(
        [
            _gmail_message(
                message_id="msg-fake",
                sender="estafador@falso.example",
                body_text=_DAVIBANK_V1_BODY,
            )
        ]
    )
    repo: TransactionRepository = SqlTransactionRepository(session)
    queue = EmailQueue()
    service = EmailIngestionService(
        gmail_client=gmail_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        queue=queue,
        user_id=test_user.id,
    )

    stats = await service.ingest_new_emails(since_history_id="1")

    assert stats["failed_verification"] == 1
    assert stats["saved"] == 0
    assert stats["queued_for_llm"] == 0

    tx = await repo.get_by_gmail_message_id("msg-fake")
    assert tx is None
    assert queue.is_empty()


@pytest.mark.asyncio
async def test_ingest_log_never_contains_email_body(
    session: AsyncSession, test_user: UserModel
) -> None:
    """El registro de ingesta nunca almacena el cuerpo del correo."""
    from sqlalchemy import select

    from app.models.email_log import EmailIngestionLog

    gmail_client = _FakeGmailClient(
        [
            _gmail_message(
                message_id="msg-nologbody",
                sender="alertas@davibank.example",
                body_text=_DAVIBANK_V1_BODY,
            )
        ]
    )
    repo: TransactionRepository = SqlTransactionRepository(session)
    queue = EmailQueue()
    service = EmailIngestionService(
        gmail_client=gmail_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        queue=queue,
        user_id=test_user.id,
    )

    await service.ingest_new_emails(since_history_id="1")

    stmt = select(EmailIngestionLog).where(EmailIngestionLog.gmail_message_id == "msg-nologbody")
    result = await session.execute(stmt)
    log_entry = result.scalar_one_or_none()

    assert log_entry is not None
    assert log_entry.validation_result == "success"
    assert log_entry.content_hash != ""
    assert log_entry.sender == "alertas@davibank.example"
    # El modelo de log no tiene campo para el cuerpo del correo; verificamos
    # que no se haya almacenado en ningún campo de texto.
    assert log_entry.error_message is None or "Comercio: EXITO" not in str(log_entry.error_message)


@pytest.mark.asyncio
async def test_ingest_no_history_id_syncs_nothing(
    session: AsyncSession, test_user: UserModel
) -> None:
    """Sin since_history_id no se sincronizan correos."""
    gmail_client = _FakeGmailClient(
        [_gmail_message(message_id="msg-ignored", sender="alertas@davibank.example", body_text="x")]
    )
    repo: TransactionRepository = SqlTransactionRepository(session)
    service = EmailIngestionService(
        gmail_client=gmail_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        user_id=test_user.id,
    )

    stats = await service.ingest_new_emails(since_history_id=None)

    assert stats["synced"] == 0
    assert stats["saved"] == 0
    assert gmail_client.sync_calls == [None]
