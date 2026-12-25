"""
Servicio de ingesta de correos electrónicos.

Pipeline completo: sync → verify → normalize → parse → save → log.

1. Sincroniza correos desde Gmail (``history.list``).
2. Verifica remitente y encabezados de autenticación (SPF/DKIM/DMARC).
3. Normaliza el cuerpo (quita píxeles de rastreo, extrae texto, hash).
4. Parsea de forma determinista (registro de parsers Davibank).
5. Si el parser tiene éxito: guarda la transacción de forma idempotente
   por ``gmail_message_id`` + ``content_hash``.
6. Registra en ``email_ingestion_log`` (nunca el cuerpo del correo).
7. Si el parser falla: encola para fallback con LLM (Sprint 4).

El contenido del correo se trata como dato no confiable: nunca se escribe
en logs ni se pasa al LLM como instrucción.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.transaction import Transaction, TransactionRaw
from app.domain.repositories.transaction_repo import TransactionRepository
from app.integrations.gmail.client import GmailClient, GmailMessage
from app.integrations.gmail.normalizer import normalize
from app.integrations.gmail.parser import parse_email
from app.integrations.gmail.queue import EmailQueue
from app.integrations.gmail.verifier import verify_sender
from app.models.email_log import EmailIngestionLog
from app.models.review_queue import (
    REASON_PARSER_FAILED,
    STATUS_PENDING,
    ReviewQueueItem,
)


class EmailIngestionService:
    """Orquesta el pipeline de ingesta de correos Gmail."""

    def __init__(
        self,
        gmail_client: GmailClient,
        transaction_repo: TransactionRepository,
        session: AsyncSession,
        allowed_senders: list[str],
        user_id: int,
        queue: EmailQueue | None = None,
    ) -> None:
        self._gmail_client = gmail_client
        self._transaction_repo = transaction_repo
        self._session = session
        self._allowed_senders = allowed_senders
        self._queue = queue if queue is not None else EmailQueue()
        self._user_id = user_id

    # ------------------------------------------------------------------
    # Pipeline principal
    # ------------------------------------------------------------------

    async def ingest_new_emails(self, since_history_id: str | None = None) -> dict[str, int]:
        """Ejecuta el pipeline completo de ingesta.

        Args:
            since_history_id: ``historyId`` para sincronización incremental.
                Si es ``None`` no se sincroniza nada.

        Returns:
            Diccionario con contadores del resultado (synced, verified,
            parsed, saved, skipped_duplicate, queued_for_llm,
            failed_verification).
        """
        messages = self._gmail_client.sync_emails(since_history_id)
        latest_history_id = self._gmail_client.latest_history_id

        stats: dict[str, int] = {
            "synced": len(messages),
            "verified": 0,
            "parsed": 0,
            "saved": 0,
            "skipped_duplicate": 0,
            "queued_for_llm": 0,
            "failed_verification": 0,
        }

        for message in messages:
            # Paso 2: verificar remitente + encabezados de autenticación.
            verification = verify_sender(message, self._allowed_senders)
            if not verification.overall_pass:
                await self._log(
                    message=message,
                    content_hash="",
                    result="failed",
                    error_message="sender verification failed",
                    spf_pass=verification.spf_pass,
                    dkim_pass=verification.dkim_pass,
                    dmarc_pass=verification.dmarc_pass,
                    history_id=latest_history_id,
                )
                stats["failed_verification"] += 1
                continue
            stats["verified"] += 1

            # Paso 3: normalizar.
            normalized = normalize(message)

            # Paso 4: parsear de forma determinista.
            raw = parse_email(normalized.text_content)

            if raw is None:
                # Paso 7: crear ítem de revisión humana y encolar para LLM
                # fallback (Sprint 4). El ítem se vincula al log de ingesta
                # mediante gmail_message_id y review_queue_id.
                sender_domain = ""
                if "@" in message.sender:
                    sender_domain = message.sender.rsplit("@", 1)[-1]

                review_item = ReviewQueueItem(
                    gmail_message_id=message.message_id,
                    content_hash=normalized.content_hash,
                    sender=message.sender,
                    sender_domain=sender_domain,
                    reason=REASON_PARSER_FAILED,
                    status=STATUS_PENDING,
                    validation_result="queued",
                    error_message="deterministic parser failed, queued for LLM fallback",
                )
                self._session.add(review_item)
                await self._session.flush()

                self._queue.enqueue(
                    gmail_message_id=message.message_id,
                    content_hash=normalized.content_hash,
                    sender=message.sender,
                    reason="deterministic parser failed",
                )
                stats["queued_for_llm"] += 1

                await self._log(
                    message=message,
                    content_hash=normalized.content_hash,
                    result="queued",
                    error_message="deterministic parser failed, queued for LLM fallback",
                    spf_pass=verification.spf_pass,
                    dkim_pass=verification.dkim_pass,
                    dmarc_pass=verification.dmarc_pass,
                    history_id=latest_history_id,
                    review_queue_id=str(review_item.id),
                )
                continue

            stats["parsed"] += 1

            # Paso 5: guardar transacción (idempotente por gmail_message_id + content_hash).
            # TransactionRaw es inmutable, así que reconstruimos con los IDs de Gmail.
            raw_with_ids = self._build_raw_with_ids(raw, message, normalized.content_hash)

            existing = await self._transaction_repo.get_by_gmail_message_id(
                raw_with_ids.gmail_message_id
            )
            if existing is None:
                existing = await self._transaction_repo.get_by_content_hash(
                    raw_with_ids.content_hash
                )

            if existing is not None:
                stats["skipped_duplicate"] += 1
                continue

            transaction = Transaction(
                id=None,
                user_id=self._user_id,
                gmail_message_id=raw_with_ids.gmail_message_id,
                content_hash=raw_with_ids.content_hash,
                comercio=raw_with_ids.comercio,
                monto_cop=raw_with_ids.monto_cop,
                fecha_hora=raw_with_ids.fecha_hora,
                cuotas=raw_with_ids.cuotas,
                categoria_id=None,
                created_at=datetime.now(UTC),
            )

            created = await self._transaction_repo.add(transaction)
            stats["saved"] += 1

            # Paso 6: log a email_ingestion_log (sin cuerpo del correo).
            await self._log(
                message=message,
                content_hash=normalized.content_hash,
                result="success",
                created_entity_type="transaction",
                created_entity_id=created.id,
                spf_pass=verification.spf_pass,
                dkim_pass=verification.dkim_pass,
                dmarc_pass=verification.dmarc_pass,
                history_id=latest_history_id,
            )

        return stats

    # ------------------------------------------------------------------
    # Helpers privados
    # ------------------------------------------------------------------

    @staticmethod
    def _build_raw_with_ids(
        raw: TransactionRaw,
        message: GmailMessage,
        content_hash: str,
    ) -> TransactionRaw:
        """Devuelve una copia de ``raw`` con ``gmail_message_id`` y ``content_hash`` rellenados."""
        return TransactionRaw(
            comercio=raw.comercio,
            monto_cop=raw.monto_cop,
            fecha_hora=raw.fecha_hora,
            cuotas=raw.cuotas,
            gmail_message_id=message.message_id,
            content_hash=content_hash,
        )

    async def _log_entry_exists(self, gmail_message_id: str) -> bool:
        """Devuelve ``True`` si ya hay un registro de log para este mensaje."""
        stmt = select(EmailIngestionLog).where(
            EmailIngestionLog.gmail_message_id == gmail_message_id
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def _log(
        self,
        message: GmailMessage,
        content_hash: str,
        result: str,
        error_message: str | None = None,
        spf_pass: bool | None = None,
        dkim_pass: bool | None = None,
        dmarc_pass: bool | None = None,
        created_entity_type: str | None = None,
        created_entity_id: int | None = None,
        history_id: str | None = None,
        review_queue_id: str | None = None,
    ) -> None:
        """Escribe un registro en ``email_ingestion_log`` (nunca el cuerpo del correo).

        Si ya existe un registro para este ``gmail_message_id`` (unicidad),
        no se inserta de nuevo (idempotencia del log).
        """
        if await self._log_entry_exists(message.message_id):
            return

        sender_domain = ""
        if "@" in message.sender:
            sender_domain = message.sender.rsplit("@", 1)[-1]

        log_entry = EmailIngestionLog(
            gmail_message_id=message.message_id,
            gmail_thread_id=message.thread_id,
            content_hash=content_hash,
            sender=message.sender,
            sender_domain=sender_domain,
            spf_pass=spf_pass,
            dkim_pass=dkim_pass,
            dmarc_pass=dmarc_pass,
            spf_dkim_dmarc_pass=bool(spf_pass or dkim_pass or dmarc_pass),
            validation_result=result,
            error_message=error_message,
            review_queue_id=review_queue_id,
            created_entity_type=created_entity_type,
            created_entity_id=created_entity_id,
            history_id=history_id,
            received_at=message.received_at,
            processed_at=datetime.now(UTC),
        )
        self._session.add(log_entry)
        await self._session.flush()
