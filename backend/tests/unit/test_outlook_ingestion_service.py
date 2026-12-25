"""
Tests unitarios para app.services.outlook_ingestion_service.

TDD: estos tests definen el contrato del servicio de ingesta de Outlook y
fallan antes de la implementación. Nunca se usan credenciales reales ni se
llama a Microsoft Graph; el cliente de Outlook se simula.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.repositories.transaction_repo import TransactionRepository
from app.infrastructure.database.models import UserModel
from app.infrastructure.repositories.sql_transaction_repo import SqlTransactionRepository
from app.integrations.outlook.client import OutlookClient, OutlookMessage
from app.services.outlook_ingestion_service import OutlookIngestionService

# ---------------------------------------------------------------------------
# Cliente de Outlook simulado
# ---------------------------------------------------------------------------


class _FakeOutlookClient(OutlookClient):
    """Sustituto de prueba de OutlookClient que devuelve mensajes precargados.

    Reproduce el comportamiento del cliente real: si ``since_delta_token`` es
    ``None`` no hay sincronización incremental posible y devuelve una lista
    vacía.
    """

    def __init__(self, messages: list[OutlookMessage]) -> None:
        self._messages = list(messages)
        self.sync_calls: list[str | None] = []
        self._latest_delta_token: str | None = "delta-100"  # noqa: S105  (valor de prueba)

    async def sync_emails(self, since_delta_token: str | None) -> list[OutlookMessage]:
        self.sync_calls.append(since_delta_token)
        if since_delta_token is None:
            return []
        return list(self._messages)

    @property
    def latest_delta_token(self) -> str | None:
        return self._latest_delta_token


# ---------------------------------------------------------------------------
# Fixtures de mensajes Outlook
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


def _outlook_message(
    message_id: str,
    sender: str,
    body: str,
    received_at: datetime = _FIXED_TIME,
    authentication_results: str | None = "spf=pass",
) -> OutlookMessage:
    """Construye un OutlookMessage mínimo para pruebas."""
    return OutlookMessage(
        message_id=message_id,
        sender=sender,
        subject="Estado de cuenta Davibank",
        body=body,
        received_date_time=received_at,
        internet_message_id=f"<{message_id}@example.com>",
        authentication_results=authentication_results,
    )


# ---------------------------------------------------------------------------
# Pruebas de integración (servicio)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_ingest_success_saves_transaction_and_logs(session: AsyncSession, test_user: UserModel) -> None:
    """Ingesta exitosa: se guarda la transacción y se registra el log."""
    outlook_client = _FakeOutlookClient(
        [
            _outlook_message(
                message_id="msg-001",
                sender="alertas@davibank.example",
                body=_DAVIBANK_V1_BODY,
            )
        ]
    )
    repo: TransactionRepository = SqlTransactionRepository(session)
    service = OutlookIngestionService(
        outlook_client=outlook_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        user_id=test_user.id,
    )

    stats = await service.ingest_outlook_emails(since_delta_token="delta-1")  # noqa: S106  (valor de prueba)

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


@pytest.mark.asyncio
async def test_ingest_duplicate_outlook_message_id_is_skipped(
    session: AsyncSession, test_user: UserModel
) -> None:
    """Mismo outlook message_id se procesa una sola vez (idempotencia)."""
    msg = _outlook_message(
        message_id="msg-dup",
        sender="alertas@davibank.example",
        body=_DAVIBANK_V1_BODY,
    )
    outlook_client = _FakeOutlookClient([msg])
    repo: TransactionRepository = SqlTransactionRepository(session)
    service = OutlookIngestionService(
        outlook_client=outlook_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        user_id=test_user.id,
    )

    # Primera pasada: guarda la transacción.
    stats1 = await service.ingest_outlook_emails(since_delta_token="delta-1")  # noqa: S106  (valor de prueba)
    assert stats1["saved"] == 1

    # Segunda pasada con el mismo mensaje: se salta como duplicado.
    stats2 = await service.ingest_outlook_emails(since_delta_token="delta-1")  # noqa: S106  (valor de prueba)
    assert stats2["saved"] == 0
    assert stats2["skipped_duplicate"] == 1

    # Sigue habiendo una sola transacción.
    all_tx = await repo.list_by_user(test_user.id)
    assert len(all_tx) == 1


@pytest.mark.asyncio
async def test_ingest_duplicate_content_hash_is_skipped(session: AsyncSession, test_user: UserModel) -> None:
    """Mismo content_hash con message_id diferente se salta."""
    outlook_client = _FakeOutlookClient(
        [
            _outlook_message(
                message_id="msg-hash-1",
                sender="alertas@davibank.example",
                body=_DAVIBANK_V1_BODY,
            ),
            _outlook_message(
                message_id="msg-hash-2",
                sender="alertas@davibank.example",
                body=_DAVIBANK_V1_BODY,
            ),
        ]
    )
    repo: TransactionRepository = SqlTransactionRepository(session)
    service = OutlookIngestionService(
        outlook_client=outlook_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        user_id=test_user.id,
    )

    stats = await service.ingest_outlook_emails(since_delta_token="delta-1")  # noqa: S106  (valor de prueba)

    assert stats["saved"] == 1
    assert stats["skipped_duplicate"] == 1

    all_tx = await repo.list_by_user(test_user.id)
    assert len(all_tx) == 1


@pytest.mark.asyncio
async def test_ingest_unparseable_email_is_queued_for_llm(session: AsyncSession, test_user: UserModel) -> None:
    """Correo que no coincide con ningún parser se registra como queued (Sprint 4)."""
    outlook_client = _FakeOutlookClient(
        [
            _outlook_message(
                message_id="msg-unparseable",
                sender="alertas@davibank.example",
                body=_UNPARSEABLE_BODY,
            )
        ]
    )
    repo: TransactionRepository = SqlTransactionRepository(session)
    service = OutlookIngestionService(
        outlook_client=outlook_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        user_id=test_user.id,
    )

    stats = await service.ingest_outlook_emails(since_delta_token="delta-1")  # noqa: S106  (valor de prueba)

    assert stats["saved"] == 0
    assert stats["parsed"] == 0
    assert stats["queued_for_llm"] == 1

    # La transacción no se guardó.
    tx = await repo.get_by_gmail_message_id("msg-unparseable")
    assert tx is None


@pytest.mark.asyncio
async def test_ingest_unauthorized_sender_is_rejected(session: AsyncSession, test_user: UserModel) -> None:
    """Remitente fuera de la lista de permitidos se rechaza y no se guarda."""
    outlook_client = _FakeOutlookClient(
        [
            _outlook_message(
                message_id="msg-fake",
                sender="estafador@falso.example",
                body=_DAVIBANK_V1_BODY,
            )
        ]
    )
    repo: TransactionRepository = SqlTransactionRepository(session)
    service = OutlookIngestionService(
        outlook_client=outlook_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        user_id=test_user.id,
    )

    stats = await service.ingest_outlook_emails(since_delta_token="delta-1")  # noqa: S106  (valor de prueba)

    assert stats["failed_verification"] == 1
    assert stats["saved"] == 0
    assert stats["queued_for_llm"] == 0

    tx = await repo.get_by_gmail_message_id("msg-fake")
    assert tx is None


@pytest.mark.asyncio
async def test_ingest_log_never_contains_email_body(session: AsyncSession, test_user: UserModel) -> None:
    """El registro de ingesta nunca almacena el cuerpo del correo."""
    from sqlalchemy import select

    from app.models.email_log import EmailIngestionLog

    outlook_client = _FakeOutlookClient(
        [
            _outlook_message(
                message_id="msg-nologbody",
                sender="alertas@davibank.example",
                body=_DAVIBANK_V1_BODY,
            )
        ]
    )
    repo: TransactionRepository = SqlTransactionRepository(session)
    service = OutlookIngestionService(
        outlook_client=outlook_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        user_id=test_user.id,
    )

    await service.ingest_outlook_emails(since_delta_token="delta-1")  # noqa: S106  (valor de prueba)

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
async def test_ingest_no_delta_token_syncs_nothing(session: AsyncSession, test_user: UserModel) -> None:
    """Sin since_delta_token no se sincronizan correos."""
    outlook_client = _FakeOutlookClient(
        [
            _outlook_message(
                message_id="msg-ignored",
                sender="alertas@davibank.example",
                body="x",
            )
        ]
    )
    repo: TransactionRepository = SqlTransactionRepository(session)
    service = OutlookIngestionService(
        outlook_client=outlook_client,
        transaction_repo=repo,
        session=session,
        allowed_senders=_ALLOWED_SENDERS,
        user_id=test_user.id,
    )

    stats = await service.ingest_outlook_emails(since_delta_token=None)

    assert stats["synced"] == 0
    assert stats["saved"] == 0
    assert outlook_client.sync_calls == [None]
