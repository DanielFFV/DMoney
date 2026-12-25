"""
Tests unitarios para app.integrations.outlook.client.

TDD: estos tests definen el contrato del cliente de Outlook/Hotmail y fallan
antes de la implementación. La API de Microsoft Graph se simula con un
transporte falso de httpx; nunca se llama a la API real ni se usan
credenciales ni datos reales de correo.
"""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import httpx
import pytest

import app.integrations.outlook.client as outlook_client_module
from app.integrations.outlook.client import OutlookClient, OutlookMessage

# ---------------------------------------------------------------------------
# Transporte falso de Microsoft Graph (inyección de dependencia)
# ---------------------------------------------------------------------------


def _make_transport(responses: list[dict]) -> httpx.MockTransport:
    """Construye un MockTransport que devuelve las respuestas en orden FIFO.

    Expone ``calls`` con las peticiones recibidas para poder afirmar sobre
    la URL y los parámetros de consulta usados.
    """

    queue: list[dict] = list(responses)
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        entry = queue.pop(0) if queue else {}
        status = entry.get("status", 200)
        json_body = entry.get("json", {"value": [], "@odata.deltaLink": None})
        return httpx.Response(status, json=json_body, request=request)

    transport = httpx.MockTransport(handler)
    transport.calls = calls  # type: ignore[attr-defined]
    return transport


def _json_response(status: int, body: dict) -> dict:
    return {"method": "GET", "status": status, "json": body}


def _outlook_message_resource(
    message_id: str,
    sender: str,
    subject: str | None,
    body: str,
    received_date_time: str,
    internet_message_id: str | None = None,
    authentication_results: str | None = None,
) -> dict:
    return {
        "id": message_id,
        "subject": subject,
        "from": {"emailAddress": {"address": sender}},
        "body": {"content": body, "contentType": "html"},
        "receivedDateTime": received_date_time,
        "internetMessageId": internet_message_id,
        "authenticationResults": authentication_results,
    }


# ---------------------------------------------------------------------------
# sync_emails
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_sync_emails_returns_messages_from_delta():
    """sync_emails devuelve los mensajes del valor de $delta."""
    delta_response = {
        "@odata.deltaLink": (
            "https://graph.microsoft.com/v1.0/me/messages/$delta?$deltatoken=delta-token-123"
        ),
        "value": [
            _outlook_message_resource(
                "msg1",
                "alertas@davibank.example",
                "Estado de cuenta",
                "<p>Pago de $45.000</p>",
                "2026-01-15T10:30:00Z",
            )
        ],
    }
    transport = _make_transport([_json_response(200, delta_response)])
    client = OutlookClient(http_client=httpx.AsyncClient(transport=transport))
    client._access_token = "test-access-token"  # noqa: S105  (valor de prueba)

    result = await client.sync_emails("previous-delta-token")

    assert len(result) == 1
    msg = result[0]
    assert isinstance(msg, OutlookMessage)
    assert msg.message_id == "msg1"
    assert msg.sender == "alertas@davibank.example"
    assert msg.subject == "Estado de cuenta"
    assert msg.body == "<p>Pago de $45.000</p>"
    assert msg.received_date_time == datetime(2026, 1, 15, 10, 30, 0, tzinfo=UTC)
    assert client.latest_delta_token == "delta-token-123"  # noqa: S105  (valor de prueba)
    # $deltatoken se envió en la request de delta (httpx codifica $ como %24).
    assert "%24deltatoken=previous-delta-token" in str(transport.calls[0].url)


@pytest.mark.asyncio
async def test_sync_emails_none_returns_empty():
    """Sin delta token inicial no hay sincronización incremental posible."""
    transport = _make_transport([])
    client = OutlookClient(http_client=httpx.AsyncClient(transport=transport))
    assert await client.sync_emails(None) == []


@pytest.mark.asyncio
async def test_sync_emails_paginates_via_next_link():
    """sync_emails recorre todas las páginas mediante @odata.nextLink."""
    page1 = {
        "@odata.nextLink": (
            "https://graph.microsoft.com/v1.0/me/messages/$delta?$skiptoken=page-2"
        ),
        "value": [
            _outlook_message_resource(
                "msg1",
                "a@b.com",
                "Uno",
                "<p>uno</p>",
                "2026-01-01T00:00:00Z",
            )
        ],
    }
    page2 = {
        "@odata.deltaLink": (
            "https://graph.microsoft.com/v1.0/me/messages/$delta?$deltatoken=delta-final"
        ),
        "value": [
            _outlook_message_resource(
                "msg2",
                "c@d.com",
                "Dos",
                "<p>dos</p>",
                "2026-01-02T00:00:00Z",
            )
        ],
    }
    transport = _make_transport(
        [
            _json_response(200, page1),
            _json_response(200, page2),
        ]
    )
    client = OutlookClient(http_client=httpx.AsyncClient(transport=transport))
    client._access_token = "test-access-token"  # noqa: S105  (valor de prueba)

    result = await client.sync_emails("initial-delta")

    assert [m.message_id for m in result] == ["msg1", "msg2"]
    assert client.latest_delta_token == "delta-final"  # noqa: S105  (valor de prueba)
    # Dos peticiones Graph: página 1 y página 2 (nextLink).
    assert len(transport.calls) == 2


# ---------------------------------------------------------------------------
# get_message
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_message_returns_parsed_message():
    """get_message devuelve un OutlookMessage con los campos parseados."""
    resource = _outlook_message_resource(
        "msg1",
        "remitente@ejemplo.com",
        "Hola mundo",
        "<p>Cuerpo HTML</p>",
        "2026-02-02T10:30:00Z",
        internet_message_id="<international@example.com>",
        authentication_results="spf=pass",
    )
    transport = _make_transport([_json_response(200, resource)])
    client = OutlookClient(http_client=httpx.AsyncClient(transport=transport))
    client._access_token = "test-access-token"  # noqa: S105  (valor de prueba)

    msg = await client.get_message("msg1")

    assert msg.message_id == "msg1"
    assert msg.sender == "remitente@ejemplo.com"
    assert msg.subject == "Hola mundo"
    assert msg.body == "<p>Cuerpo HTML</p>"
    assert msg.received_date_time == datetime(2026, 2, 2, 10, 30, 0, tzinfo=UTC)
    assert msg.internet_message_id == "<international@example.com>"
    assert msg.authentication_results == "spf=pass"


# ---------------------------------------------------------------------------
# Renovación del access token
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_ensure_access_token_requests_token_from_endpoint():
    """El cliente solicita un access token al endpoint de Microsoft OAuth2."""
    token_response = {"access_token": "new-access-token", "expires_in": 3600}
    token_calls: list[httpx.Request] = []

    def token_handler(request: httpx.Request) -> httpx.Response:
        token_calls.append(request)
        assert str(request.url).endswith("/oauth2/v2.0/token")
        return httpx.Response(200, json=token_response, request=request)

    graph_responses = [
        _json_response(
            200,
            {
                "@odata.deltaLink": None,
                "value": [
                    _outlook_message_resource("m1", "a@b.com", None, "", "2026-01-01T00:00:00Z")
                ],
            },
        )
    ]
    graph_queue = list(graph_responses)

    def graph_handler(request: httpx.Request) -> httpx.Response:
        entry = graph_queue.pop(0) if graph_queue else {}
        status = entry.get("status", 200)
        json_body = entry.get("json", {"value": [], "@odata.deltaLink": None})
        return httpx.Response(status, json=json_body, request=request)

    def combined_handler(request: httpx.Request) -> httpx.Response:
        if "/oauth2/v2.0/token" in str(request.url):
            return token_handler(request)
        return graph_handler(request)

    transport = httpx.MockTransport(combined_handler)
    client = OutlookClient(
        http_client=httpx.AsyncClient(transport=transport),
        client_id="client-id",
        client_secret="client-secret",  # noqa: S106  (valor de prueba)
        refresh_token="refresh-token",  # noqa: S106  (valor de prueba)
        tenant_id="common",
    )

    await client.sync_emails("tok")

    assert client._access_token == "new-access-token"  # noqa: S105  (valor de prueba)
    assert len(token_calls) == 1
    body = token_calls[0].content.decode()
    assert "client_id=client-id" in body
    assert "grant_type=refresh_token" in body


def test_missing_refresh_token_raises(monkeypatch):
    """Falta OUTLOOK_REFRESH_TOKEN -> error claro."""
    monkeypatch.setattr(
        outlook_client_module,
        "settings",
        SimpleNamespace(
            outlook_client_id="client-id",
            outlook_client_secret="client-secret",  # noqa: S106  (valor de prueba)
            outlook_refresh_token=None,
            outlook_tenant_id="common",
            outlook_token_encryption_key=None,
        ),
    )
    client = OutlookClient.__new__(OutlookClient)
    client._client_id = "client-id"
    client._client_secret = "client-secret"  # noqa: S105  (valor de prueba)
    client._refresh_token = None
    client._tenant_id = "common"
    client._access_token = None
    client._http = httpx.AsyncClient()
    client._owns_http = False

    import asyncio

    with pytest.raises(ValueError, match="OUTLOOK_REFRESH_TOKEN"):
        asyncio.run(client._ensure_access_token())


# ---------------------------------------------------------------------------
# Token cifrado en reposo (Fernet)
# ---------------------------------------------------------------------------


def test_resolve_refresh_token_decrypted_with_fernet_key(monkeypatch):
    """Con clave Fernet, el refresh token se descifra antes de usarse."""
    from cryptography.fernet import Fernet

    key = Fernet.generate_key().decode()
    encrypted = Fernet(key.encode("utf-8")).encrypt(b"secret-refresh-token").decode()

    monkeypatch.setattr(
        outlook_client_module,
        "settings",
        SimpleNamespace(
            outlook_client_id="client-id",
            outlook_client_secret="client-secret",  # noqa: S106  (valor de prueba)
            outlook_refresh_token=encrypted,
            outlook_tenant_id="common",
            outlook_token_encryption_key=key,
        ),
    )
    client = OutlookClient.__new__(OutlookClient)
    client._refresh_token = encrypted
    client._tenant_id = "common"

    assert client._resolve_refresh_token() == "secret-refresh-token"


def test_tokens_are_not_logged(caplog, monkeypatch):
    """El cliente nunca escribe el refresh token ni el access token en logs."""
    monkeypatch.setattr(
        outlook_client_module,
        "settings",
        SimpleNamespace(
            outlook_refresh_token="super-secreto-refresh",  # noqa: S106  (valor de prueba)
            outlook_client_id="client-id",
            outlook_client_secret="client-secret",  # noqa: S106  (valor de prueba)
            outlook_tenant_id="common",
            outlook_token_encryption_key=None,
        ),
    )
    client = OutlookClient.__new__(OutlookClient)
    client._access_token = "access-secreto"  # noqa: S105  (valor de prueba)
    client._refresh_token = "super-secreto-refresh"  # noqa: S105  (valor de prueba)
    client._http = httpx.AsyncClient()

    import asyncio

    asyncio.run(client.sync_emails(None))

    logged = caplog.text
    assert "super-secreto-refresh" not in logged
    assert "access-secreto" not in logged
