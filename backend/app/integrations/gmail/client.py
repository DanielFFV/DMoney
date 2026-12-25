"""
Cliente de Gmail API de sólo lectura.

Ofrece sincronización incremental mediante ``history.list``, obtención de un
mensaje individual y consulta de historial. Todas las operaciones son de
sólo lectura (scope ``gmail.readonly``).

Seguridad:
- El refresh token se obtiene de la configuración y, si está configurada una
  clave Fernet (``GMAIL_TOKEN_ENCRYPTION_KEY``), se descifra en memoria
  antes de usarse. Nunca se escribe en logs ni se persiste por este cliente.
- Se usa ``google-api-python-client`` con ``google-auth`` para la renovación
  automática del access token mediante el refresh token.

El historial de sincronización (el ``historyId`` más reciente observado) se
expone a través de ``latest_history_id`` para que el llamador lo persista,
por ejemplo en ``email_ingestion_log``, y lo use como ``since_history_id`` en
la siguiente sincronización incremental.
"""

from __future__ import annotations

import base64
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from cryptography.fernet import Fernet
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import (  # type: ignore[import-untyped]
    Resource,
    build,
)

from app.core.config import settings

logger = logging.getLogger(__name__)

GMAIL_API_VERSION = "v1"
TOKEN_URI = "https://oauth2.googleapis.com/token"  # noqa: S105  (endpoint público de Google, no un secreto)

# Nombres de encabezado de Gmail que nos interesan.
_HEADER_SUBJECT = "subject"
_HEADER_FROM = "from"
_HEADER_DATE = "date"


@dataclass(frozen=True)
class GmailMessage:
    """Mensaje de Gmail normalizado."""

    message_id: str
    thread_id: str
    snippet: str
    subject: str
    sender: str
    received_at: datetime
    history_id: str
    body_text: str | None = None


@dataclass(frozen=True)
class HistoryEntry:
    """Entrada devuelta por ``history.list`` de Gmail."""

    history_id: str
    messages: list[GmailMessage]


class GmailClient:
    """Cliente de Gmail API de sólo lectura."""

    def __init__(self, service: Resource | None = None) -> None:
        """Crea el cliente.

        Args:
            service: recurso de la API de Gmail ya inicializado. Si se omite,
                se construye a partir de la configuración (``settings``). Se
                inyecta principalmente para pruebas.
        """
        self._service = service if service is not None else self._build_service()
        self._latest_history_id: str | None = None

    # ------------------------------------------------------------------
    # Construcción del servicio (credenciales OAuth2)
    # ------------------------------------------------------------------

    def _build_service(self) -> Resource:
        """Construye el recurso de Gmail usando OAuth2 con refresh token."""
        client_id = settings.google_client_id
        client_secret = settings.google_client_secret
        if client_id is None or client_secret is None:
            raise ValueError("GOOGLE_CLIENT_ID y GOOGLE_CLIENT_SECRET deben estar configurados")

        credentials = Credentials(  # type: ignore[no-untyped-call]
            token=None,
            refresh_token=self._resolve_refresh_token(),
            client_id=client_id,
            client_secret=client_secret,
            token_uri=TOKEN_URI,
        )
        credentials.refresh(Request())  # type: ignore[no-untyped-call]
        return build(
            "gmail",
            GMAIL_API_VERSION,
            credentials=credentials,
            cache_discovery=False,
        )

    def _resolve_refresh_token(self) -> str:
        """Devuelve el refresh token, descifrado con Fernet si corresponde.

        El refresh token se considera "cifrado en reposo" cuando está
        configurada ``GMAIL_TOKEN_ENCRYPTION_KEY``. Nunca se registra en logs.
        """
        encrypted = settings.gmail_refresh_token
        if not encrypted:
            raise ValueError("GMAIL_REFRESH_TOKEN no está configurado")
        encryption_key = settings.gmail_token_encryption_key
        if encryption_key:
            return _decrypt_token(encrypted, encryption_key)
        return encrypted

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------

    @property
    def latest_history_id(self) -> str | None:
        """Último ``historyId`` observado tras una sincronización o consulta."""
        return self._latest_history_id

    def sync_emails(self, since_history_id: str | None) -> list[GmailMessage]:
        """Sincroniza correos desde un ``historyId`` (sólo lectura).

        Usa ``history.list`` para obtener los cambios desde
        ``since_history_id`` y devuelve los mensajes afectados. Actualiza
        ``latest_history_id`` con el valor más reciente observado para que el
        llamador pueda persistirlo (p. ej. en ``email_ingestion_log``).

        Args:
            since_history_id: ``historyId`` a partir del cual sincronizar. Si
                es ``None`` no hay punto de partida incremental y se devuelve
                una lista vacía.
        """
        if since_history_id is None:
            return []

        messages: list[GmailMessage] = []
        page_token: str | None = None
        max_history_id: int | None = None

        while True:
            request = (
                self._service.users()
                .history()
                .list(
                    userId="me",
                    startHistoryId=since_history_id,
                    pageToken=page_token,
                )
            )
            response: dict[str, Any] = request.execute()

            max_history_id = self._max_history_id(max_history_id, response.get("historyId"))

            for entry in response.get("history", []):
                max_history_id = self._max_history_id(max_history_id, entry.get("id"))
                messages.extend(self._messages_from_entry(entry))

            page_token = response.get("nextPageToken")
            if not page_token:
                break

        if max_history_id is not None:
            self._latest_history_id = str(max_history_id)
        return messages

    def get_message(self, message_id: str) -> GmailMessage:
        """Obtiene un único mensaje de Gmail por su ID."""
        request = self._service.users().messages().get(userId="me", id=message_id, format="full")
        resource: dict[str, Any] = request.execute()
        return _parse_message(resource)

    def get_history(self, history_id: str) -> list[HistoryEntry]:
        """Devuelve las entradas de historial desde ``history_id``."""
        entries: list[HistoryEntry] = []
        page_token: str | None = None
        max_history_id: int | None = None

        while True:
            request = (
                self._service.users()
                .history()
                .list(
                    userId="me",
                    startHistoryId=history_id,
                    pageToken=page_token,
                )
            )
            response: dict[str, Any] = request.execute()

            max_history_id = self._max_history_id(max_history_id, response.get("historyId"))

            for entry in response.get("history", []):
                max_history_id = self._max_history_id(max_history_id, entry.get("id"))
                entries.append(self._entry_from_history(entry))

            page_token = response.get("nextPageToken")
            if not page_token:
                break

        if max_history_id is not None:
            self._latest_history_id = str(max_history_id)
        return entries

    # ------------------------------------------------------------------
    # Helpers internos
    # ------------------------------------------------------------------

    @staticmethod
    def _max_history_id(current: int | None, value: str | int | None) -> int | None:
        """Devuelve el mayor ``historyId`` visto como entero."""
        if value is None:
            return current
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            return current
        if current is None or parsed > current:
            return parsed
        return current

    def _messages_from_entry(self, entry: dict[str, Any]) -> list[GmailMessage]:
        messages: list[GmailMessage] = []
        entry_id = str(entry.get("id", ""))
        for msg in entry.get("messages", []):
            message_id = msg.get("id")
            if not message_id:
                continue
            try:
                full = (
                    self._service.users()
                    .messages()
                    .get(userId="me", id=message_id, format="full")
                    .execute()
                )
                messages.append(_parse_message(full, entry_id))
            except Exception:  # un fallo de un mensaje no detiene la sincronía
                logger.warning("No se pudo obtener el mensaje %s", message_id)
        return messages

    def _entry_from_history(self, entry: dict[str, Any]) -> HistoryEntry:
        entry_id = str(entry.get("id", ""))
        messages: list[GmailMessage] = []
        for msg in entry.get("messages", []):
            message_id = msg.get("id")
            if not message_id:
                continue
            try:
                full = (
                    self._service.users()
                    .messages()
                    .get(userId="me", id=message_id, format="full")
                    .execute()
                )
                messages.append(_parse_message(full, entry_id))
            except Exception:  # idem: un fallo de un mensaje no detiene la sincronía
                logger.warning("No se pudo obtener el mensaje %s", message_id)
        return HistoryEntry(history_id=entry_id, messages=messages)


def _parse_message(resource: dict[str, Any], history_id: str = "") -> GmailMessage:
    """Convierte un recurso de ``message.get`` de Gmail en ``GmailMessage``."""
    headers = {h.get("name", "").lower(): h.get("value", "") for h in _headers(resource)}
    subject = headers.get(_HEADER_SUBJECT, "")
    sender = headers.get(_HEADER_FROM, "")
    date_header = headers.get(_HEADER_DATE, "")
    received_at = _parse_gmail_date(date_header) or _epoch_to_datetime(resource.get("internalDate"))
    return GmailMessage(
        message_id=str(resource.get("id", "")),
        thread_id=str(resource.get("threadId", "")),
        snippet=str(resource.get("snippet", "")),
        subject=subject,
        sender=sender,
        received_at=received_at,
        history_id=history_id or str(resource.get("historyId", "")),
        body_text=_extract_body_text(resource),
    )


def _headers(resource: dict[str, Any]) -> list[dict[str, str]]:
    payload = resource.get("payload", {})
    return payload.get("headers", []) if isinstance(payload, dict) else []


def _parse_gmail_date(value: str) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.strptime(value, "%a, %d %b %Y %H:%M:%S %z")
        return parsed.astimezone(UTC)
    except (ValueError, TypeError):
        return None


def _epoch_to_datetime(value: str | int | None) -> datetime:
    if value is None:
        return datetime.min.replace(tzinfo=UTC)
    try:
        return datetime.fromtimestamp(int(value) / 1000, tz=UTC)
    except (TypeError, ValueError):
        return datetime.min.replace(tzinfo=UTC)


def _extract_body_text(resource: dict[str, Any]) -> str | None:
    """Extrae el cuerpo de texto plano de un mensaje de Gmail."""
    payload = resource.get("payload", {})
    if not isinstance(payload, dict):
        return None
    body = payload.get("body", {})
    data = body.get("data")
    if data:
        return _decode_base64url(data)
    for part in payload.get("parts", []) or []:
        part_data = part.get("body", {}).get("data")
        if part_data:
            return _decode_base64url(part_data)
    return None


def _decode_base64url(data: str) -> str:
    padded = data + "=" * ((4 - len(data) % 4) % 4)
    decoded = base64.urlsafe_b64decode(padded)
    return decoded.decode("utf-8", errors="replace")


def _decrypt_token(encrypted: str, key: str) -> str:
    """Descifra un token cifrado con Fernet."""
    fernet = Fernet(key.encode("utf-8"))
    return fernet.decrypt(encrypted.encode("utf-8")).decode("utf-8")
