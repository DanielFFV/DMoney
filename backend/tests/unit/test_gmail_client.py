"""
Tests unitarios para app.integrations.gmail.client.

TDD: estos tests definen el contrato del cliente de Gmail y fallan antes de la
implementación. La API de Gmail se simula con un servicio falso; nunca se
llama a la API real ni se usan credenciales reales.
"""

from __future__ import annotations

import base64
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

import app.integrations.gmail.client as gmail_client_module
from app.integrations.gmail.client import (
    GmailClient,
    GmailMessage,
    HistoryEntry,
)

# ---------------------------------------------------------------------------
# Servicio falso de la API de Gmail (inyección de dependencia)
# ---------------------------------------------------------------------------


class _FakeRequest:
    """Simula el objeto de request de googleapiclient (tiene .execute())."""

    def __init__(self, response: dict) -> None:
        self._response = response

    def execute(self) -> dict:
        return self._response


class HttpErrorMockError(Exception):
    """Simula googleapiclient.errors.HttpError (p. ej. 404 de Gmail)."""

    def __init__(self, message_id: str) -> None:
        self.message_id = message_id
        super().__init__(
            f"GET https://gmail.googleapis.com/.../messages/{message_id}: "
            "404 Not Found"
        )


class _FakeHistoryResource:
    """Simula users().history() con soporte de paginación."""

    def __init__(self, pages: list[dict]) -> None:
        self._pages = list(pages)
        self.calls: list[dict] = []

    def list(self, **kwargs: object) -> _FakeRequest:
        self.calls.append(kwargs)
        page = self._pages.pop(0) if self._pages else {"history": [], "historyId": "0"}
        return _FakeRequest(page)


class _FakeMessagesResource:
    """Simula users().messages() devolviendo un recurso por message_id."""

    def __init__(self, messages: dict[str, dict]) -> None:
        self._messages = dict(messages)
        self.calls: list[dict] = []

    def get(self, **kwargs: object) -> _FakeRequest:
        self.calls.append(kwargs)
        message_id = kwargs.get("id")
        if message_id not in self._messages:
            # Simula el comportamiento real de Gmail: HttpError 404 para ID
            # inexistente.
            raise HttpErrorMockError(message_id)
        return _FakeRequest(self._messages[message_id])


class _FakeUsersResource:
    def __init__(self, history: _FakeHistoryResource, messages: _FakeMessagesResource) -> None:
        self._history = history
        self._messages = messages

    def history(self) -> _FakeHistoryResource:
        return self._history

    def messages(self) -> _FakeMessagesResource:
        return self._messages


class FakeGmailService:
    """Sustituto de prueba del recurso de la API de Gmail."""

    def __init__(self, history_pages: list[dict], messages: dict[str, dict]) -> None:
        self.users_resource = _FakeUsersResource(
            _FakeHistoryResource(history_pages),
            _FakeMessagesResource(messages),
        )

    def users(self) -> _FakeUsersResource:
        return self.users_resource


# ---------------------------------------------------------------------------
# Constructores de recursos de mensaje
# ---------------------------------------------------------------------------


def _message_resource(
    message_id: str,
    thread_id: str,
    subject: str,
    sender: str,
    date_header: str,
    body_text: str,
    history_id: str = "1",
) -> dict:
    """Construye un recurso message.get de Gmail con cuerpo de texto plano."""
    encoded = base64.urlsafe_b64encode(body_text.encode("utf-8")).decode("ascii")
    headers = [
        {"name": "Subject", "value": subject},
        {"name": "From", "value": sender},
        {"name": "Date", "value": date_header},
    ]
    return {
        "id": message_id,
        "threadId": thread_id,
        "snippet": body_text[:60],
        "payload": {"headers": headers, "body": {"data": encoded}},
        "internalDate": "1700000000000",
        "historyId": history_id,
    }


# ---------------------------------------------------------------------------
# sync_emails
# ---------------------------------------------------------------------------


def test_sync_emails_returns_messages_from_history():
    """sync_emails devuelve los mensajes de cada entrada de history.list."""
    service = FakeGmailService(
        history_pages=[
            {
                "historyId": "100",
                "history": [
                    {
                        "id": "50",
                        "messages": [{"id": "msg1"}],
                    },
                ],
            },
        ],
        messages={
            "msg1": _message_resource(
                "msg1",
                "thread1",
                "Factura Davibank",
                "alertas@davivienda.com",
                "Fri, 01 Jan 2026 00:00:00 +0000",
                "Pago de $45.000",
            ),
        },
    )
    client = GmailClient(service=service)

    result = client.sync_emails("1")

    assert len(result) == 1
    msg = result[0]
    assert isinstance(msg, GmailMessage)
    assert msg.message_id == "msg1"
    assert msg.thread_id == "thread1"
    assert msg.subject == "Factura Davibank"
    assert msg.sender == "alertas@davivienda.com"
    assert msg.body_text == "Pago de $45.000"
    # El history_id se toma de la entrada de historial.
    assert msg.history_id == "50"
    # El cliente expone el historyId más reciente para que el llamador lo
    # persista (p. ej. en email_ingestion_log).
    assert client.latest_history_id == "100"

    # history.list se invocó con startHistoryId="1".
    assert service.users_resource._history.calls[0]["startHistoryId"] == "1"


def test_sync_emails_none_returns_empty():
    """Sin historyId inicial no hay sincronización incremental posible."""
    client = GmailClient(service=FakeGmailService([], {}))
    assert client.sync_emails(None) == []


def test_sync_emails_paginates():
    """sync_emails recorre todas las páginas de history.list."""
    service = FakeGmailService(
        history_pages=[
            {
                "historyId": "100",
                "nextPageToken": "page2",
                "history": [{"id": "50", "messages": [{"id": "msg1"}]}],
            },
            {
                "historyId": "101",
                "history": [{"id": "51", "messages": [{"id": "msg2"}]}],
            },
        ],
        messages={
            "msg1": _message_resource(
                "msg1", "t1", "Asunto 1", "a@b.com", "Fri, 01 Jan 2026 00:00:00 +0000", "c1"
            ),
            "msg2": _message_resource(
                "msg2", "t2", "Asunto 2", "c@d.com", "Fri, 02 Jan 2026 00:00:00 +0000", "c2"
            ),
        },
    )
    client = GmailClient(service=service)

    result = client.sync_emails("1")

    assert [m.message_id for m in result] == ["msg1", "msg2"]
    assert client.latest_history_id == "101"
    assert len(service.users_resource._history.calls) == 2


# ---------------------------------------------------------------------------
# get_message
# ---------------------------------------------------------------------------


def test_get_message_returns_parsed_message():
    """get_message devuelve un GmailMessage con los campos parseados."""
    service = FakeGmailService(
        [],
        {
            "msg1": _message_resource(
                "msg1",
                "thread1",
                "Hola mundo",
                "remitente@ejemplo.com",
                "Mon, 02 Feb 2026 10:30:00 +0000",
                "Cuerpo del mensaje",
            ),
        },
    )
    client = GmailClient(service=service)

    msg = client.get_message("msg1")

    assert msg.message_id == "msg1"
    assert msg.thread_id == "thread1"
    assert msg.subject == "Hola mundo"
    assert msg.sender == "remitente@ejemplo.com"
    assert msg.body_text == "Cuerpo del mensaje"
    assert msg.received_at == datetime(2026, 2, 2, 10, 30, 0, tzinfo=UTC)
    assert service.users_resource._messages.calls[0]["id"] == "msg1"


def test_get_message_unknown_id_raises():
    """get_message propaga el error de Gmail (p. ej. HttpError 404) para ID inexistente."""
    service = FakeGmailService([], {})
    client = GmailClient(service=service)

    with pytest.raises(HttpErrorMockError, match="inexistente"):
        client.get_message("inexistente")


# ---------------------------------------------------------------------------
# get_history
# ---------------------------------------------------------------------------


def test_get_history_returns_entries():
    """get_history devuelve una entrada de HistoryEntry por cada entrada."""
    service = FakeGmailService(
        history_pages=[
            {
                "historyId": "200",
                "history": [
                    {
                        "id": "60",
                        "messages": [{"id": "msg1"}, {"id": "msg2"}],
                    },
                    {"id": "61", "messages": []},
                ],
            },
        ],
        messages={
            "msg1": _message_resource(
                "msg1", "t1", "Uno", "a@b.com", "Fri, 01 Jan 2026 00:00:00 +0000", "c1"
            ),
            "msg2": _message_resource(
                "msg2", "t2", "Dos", "c@d.com", "Fri, 02 Jan 2026 00:00:00 +0000", "c2"
            ),
        },
    )
    client = GmailClient(service=service)

    entries = client.get_history("1")

    assert len(entries) == 2
    assert all(isinstance(e, HistoryEntry) for e in entries)
    assert entries[0].history_id == "60"
    assert [m.message_id for m in entries[0].messages] == ["msg1", "msg2"]
    assert entries[1].history_id == "61"
    assert entries[1].messages == []
    assert client.latest_history_id == "200"


def test_get_history_paginates():
    """get_history recorre todas las páginas de history.list."""
    service = FakeGmailService(
        history_pages=[
            {
                "historyId": "200",
                "nextPageToken": "page2",
                "history": [{"id": "60", "messages": [{"id": "msg1"}]}],
            },
            {
                "historyId": "201",
                "history": [{"id": "61", "messages": [{"id": "msg2"}]}],
            },
        ],
        messages={
            "msg1": _message_resource(
                "msg1", "t1", "A", "a@b.com", "Fri, 01 Jan 2026 00:00:00 +0000", "c1"
            ),
            "msg2": _message_resource(
                "msg2", "t2", "B", "c@d.com", "Fri, 02 Jan 2026 00:00:00 +0000", "c2"
            ),
        },
    )
    client = GmailClient(service=service)

    entries = client.get_history("1")

    assert [e.history_id for e in entries] == ["60", "61"]
    assert len(service.users_resource._history.calls) == 2


# ---------------------------------------------------------------------------
# Token cifrado en reposo (Fernet)
# ---------------------------------------------------------------------------


def _client_without_init() -> GmailClient:
    """Instancia GmailClient sin ejecutar __init__ (evita _build_service)."""
    return GmailClient.__new__(GmailClient)


def test_resolve_refresh_token_plaintext_when_no_encryption_key(monkeypatch):
    """Sin clave Fernet, el refresh token se usa tal cual."""
    monkeypatch.setattr(
        gmail_client_module,
        "settings",
        SimpleNamespace(
            gmail_refresh_token="plain-refresh-token",  # noqa: S106  (valor de prueba, no un secreto real)
            gmail_token_encryption_key=None,
        ),
    )
    client = _client_without_init()
    assert client._resolve_refresh_token() == "plain-refresh-token"


def test_resolve_refresh_token_decrypted_with_fernet_key(monkeypatch):
    """Con clave Fernet, el refresh token se descifra antes de usarse."""
    from cryptography.fernet import Fernet

    key = Fernet.generate_key().decode()
    encrypted = Fernet(key.encode("utf-8")).encrypt(b"secret-refresh-token").decode()
    monkeypatch.setattr(
        gmail_client_module,
        "settings",
        SimpleNamespace(
            gmail_refresh_token=encrypted,
            gmail_token_encryption_key=key,
        ),
    )
    client = _client_without_init()
    assert client._resolve_refresh_token() == "secret-refresh-token"


def test_missing_refresh_token_raises(monkeypatch):
    """Falta GMAIL_REFRESH_TOKEN -> error claro."""
    monkeypatch.setattr(
        gmail_client_module,
        "settings",
        SimpleNamespace(
            gmail_refresh_token=None,
            gmail_token_encryption_key=None,
        ),
    )
    client = _client_without_init()
    with pytest.raises(ValueError, match="GMAIL_REFRESH_TOKEN"):
        client._resolve_refresh_token()


# ---------------------------------------------------------------------------
# Nunca se registran tokens en logs
# ---------------------------------------------------------------------------


def test_tokens_are_not_logged(caplog, monkeypatch):
    """El cliente nunca escribe el refresh token ni el access token en logs."""
    monkeypatch.setattr(
        gmail_client_module,
        "settings",
        SimpleNamespace(
            gmail_refresh_token="super-secreto-refresh",  # noqa: S106  (valor de prueba)
            gmail_token_encryption_key=None,
            google_client_id="client-id",
            google_client_secret="client-secret",  # noqa: S106  (valor de prueba)
        ),
    )
    # Inyectamos un servicio para no llamar a la API real; _build_service no
    # se ejecuta, pero comprobamos que no hay logging de tokens en el módulo.
    client = GmailClient.__new__(GmailClient)
    client._service = FakeGmailService([], {})  # type: ignore[assignment]

    client.sync_emails("1")

    logged = caplog.text
    assert "super-secreto-refresh" not in logged
