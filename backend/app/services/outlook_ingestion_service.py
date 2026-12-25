"""
Servicio de ingesta de correos de Outlook/Hotmail (Microsoft Graph API).

Pipeline completo: sync → verify → normalize → parse → save → log.

1. Sincroniza correos desde Microsoft Graph (consultas delta ``$delta``).
2. Verifica remitente y encabezados de autenticación (SPF/DKIM/DMARC).
3. Normaliza el cuerpo (quita píxeles de rastreo, extrae texto, hash).
4. Parsea de forma determinista (reutiliza el registro de parsers Davibank).
5. Si el parser tiene éxito: guarda la transacción de forma idempotente
   por ``outlook_message_id`` + ``content_hash``.
6. Registra en ``email_ingestion_log`` con proveedor "outlook"
   (nunca el cuerpo del correo).
7. Si el parser falla: se registra como "queued" (fallback LLM en Sprint 4).

El contenido del correo se trata como dato no confiable: nunca se escribe
en logs ni se pasa al LLM como instrucción.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.transaction import Transaction, TransactionRaw
from app.domain.repositories.transaction_repo import TransactionRepository
from app.integrations.gmail.parser import parse_email
from app.integrations.outlook.client import OutlookClient, OutlookMessage
from app.integrations.outlook.normalizer import normalize
from app.integrations.outlook.verifier import verify_sender
from app.models.email_log import EmailIngestionLog


class OutlookIngestionService:
    """Orquesta el pipeline de ingesta de correos Outlook/Hotmail."""

    def __init__(
        self,
        outlook_client: OutlookClient,
        transaction_repo: TransactionRepository,
        session: AsyncSession,
        allowed_senders: list[str],
        user_id: int,
    ) -> None:
        self._outlook_client = outlook_client
        self._transaction_repo = transaction_repo
        self._session = session
        self._allowed_senders = allowed_senders
        self._user_id = user_id

    # ------------------------------------------------------------------
    # Pipeline principal
    # ------------------------------------------------------------------

    async def ingest_outlook_emails(self, since_delta_token: str | None = None) -> dict[str, int]:
        """Ejecuta el pipeline completo de ingesta de Outlook.

        Args:
            since_delta_token: token delta para sincronización incremental.
                Si es ``None`` no se sincroniza nada.

        Returns:
            Diccionario con contadores del resultado (synced, verified,
            parsed, saved, skipped_duplicate, queued_for_llm,
            failed_verification).
        """
        messages = await self._outlook_client.sync_emails(since_delta_token)
        latest_delta_token = self._outlook_client.latest_delta_token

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
                    delta_token=latest_delta_token,
                )
                stats["failed_verification"] += 1
                continue
            stats["verified"] += 1

            # Paso 3: normalizar.
            normalized = normalize(message)

            # Paso 4: parsear de forma determinista (reusa parsers Davibank).
            raw = parse_email(normalized.text_content)

            if raw is None:
                # Paso 7: se registra como en cola para fallback LLM (Sprint 4).
                await self._log(
                    message=message,
                    content_hash=normalized.content_hash,
                    result="queued",
                    error_message="deterministic parser failed, queued for LLM fallback",
                    spf_pass=verification.spf_pass,
                    dkim_pass=verification.dkim_pass,
                    dmarc_pass=verification.dmarc_pass,
                    delta_token=latest_delta_token,
                )
                stats["queued_for_llm"] += 1
                continue

            stats["parsed"] += 1

            # Paso 5: guardar transacción (idempotente por message_id + content_hash).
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
                delta_token=latest_delta_token,
            )

        return stats

    # ------------------------------------------------------------------
    # Helpers privados
    # ------------------------------------------------------------------

    @staticmethod
    def _build_raw_with_ids(
        raw: TransactionRaw,
        message: OutlookMessage,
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

    async def _log_entry_exists(self, message_id: str) -> bool:
        """Devuelve ``True`` si ya hay un registro de log para este mensaje."""
        stmt = select(EmailIngestionLog).where(EmailIngestionLog.gmail_message_id == message_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def _log(
        self,
        message: OutlookMessage,
        content_hash: str,
        result: str,
        error_message: str | None = None,
        spf_pass: bool | None = None,
        dkim_pass: bool | None = None,
        dmarc_pass: bool | None = None,
        created_entity_type: str | None = None,
        created_entity_id: int | None = None,
        delta_token: str | None = None,
    ) -> None:
        """Escribe un registro en ``email_ingestion_log`` (nunca el cuerpo del correo).

        Si ya existe un registro para este ``message_id`` (unicidad),
        no se inserta de nuevo (idempotencia del log).
        """
        if await self._log_entry_exists(message.message_id):
            return

        sender_domain = ""
        if "@" in message.sender:
            sender_domain = message.sender.rsplit("@", 1)[-1]

        log_entry = EmailIngestionLog(
            gmail_message_id=message.message_id,
            outlook_message_id=message.message_id,
            provider="outlook",
            gmail_thread_id=message.internet_message_id,
            history_id=delta_token,
            content_hash=content_hash,
            sender=message.sender,
            sender_domain=sender_domain,
            spf_pass=spf_pass,
            dkim_pass=dkim_pass,
            dmarc_pass=dmarc_pass,
            spf_dkim_dmarc_pass=bool(spf_pass or dkim_pass or dmarc_pass),
            validation_result=result,
            error_message=error_message,
            review_queue_id=None,
            created_entity_type=created_entity_type,
            created_entity_id=created_entity_id,
            received_at=message.received_date_time,
            processed_at=datetime.now(UTC),
        )
        self._session.add(log_entry)
        await self._session.flush()
