"""
Cliente de Microsoft Graph API para Outlook/Hotmail (sólo lectura).

Ofrece sincronización incremental mediante consultas delta (``delta``),
obtención de un mensaje individual y renovación automática del access token
mediante el refresh token de OAuth2.

Seguridad:
- El refresh token se obtiene de la configuración y, si está configurada una
  clave Fernet (``OUTLOOK_TOKEN_ENCRYPTION_KEY``), se descifra en memoria
  antes de usarse. Nunca se escribe en logs ni se persiste por este cliente.
- Se usa ``httpx`` para llamar a Microsoft Graph con el access token en el
  encabezado ``Authorization: Bearer ...``.

El token delta (``@odata.deltaLink``) más reciente observado se expone a
través de ``latest_delta_token`` para que el llamador lo persista, por
ejemplo en ``email_ingestion_log``, y lo use como ``since_delta_token`` en la
siguiente sincronización incremental.

Nota: la persistencia real del token delta queda fuera de este cliente y es
responsabilidad del llamador (servicio de ingesta, Tarea 3.6).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings

logger = logging.getLogger(__name__)

GRAPH_BASE_URL = "https://graph.microsoft.com/v1.0"
TOKEN_URL_TEMPLATE = "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"  # noqa: S105  (endpoint público, no secreto)

# Campos solicitados a Graph para reducir el tamaño de la respuesta.
_MESSAGES_FIELDS = "id,subject,from,body,receivedDateTime,internetMessageId,authenticationResults"

# Margen de seguridad para renovar el access token antes de que expire.
_TOKEN_REFRESH_BUFFER_SECONDS = 60


@dataclass(frozen=True)
class OutlookMessage:
    """Mensaje de Outlook/Hotmail normalizado a partir de Microsoft Graph."""

    message_id: str
    """Identificador del mensaje en Microsoft Graph."""
    sender: str
    """Dirección de correo del remitente."""
    subject: str | None
    """Asunto del mensaje, si lo tiene."""
    body: str
    """Cuerpo del mensaje en HTML."""
    received_date_time: datetime | None
    """Fecha y hora de recepción (UTC). Puede ser ``None`` si no se pudo parsear."""
    internet_message_id: str | None = None
    """Identificador de mensaje RFC 822 (Internet Message ID)."""
    authentication_results: str | None = None
    """Valor del encabezado Authentication-Results, si Graph lo expone."""


class OutlookClient:
    """Cliente de Microsoft Graph API de sólo lectura para Outlook/Hotmail."""

    def __init__(
        self,
        http_client: httpx.AsyncClient | None = None,
        client_id: str | None = None,
        client_secret: str | None = None,
        refresh_token: str | None = None,
        tenant_id: str | None = None,
    ) -> None:
        """Crea el cliente.

        Cuando se inyecta ``http_client`` (modo prueba) no se realiza ninguna
        llamada de red en el constructor; el llamador controla las respuestas
        a través del cliente HTTP inyectado y puede fijar
        ``_access_token`` directamente para omitir la renovación.

        Cuando no se inyecta ``http_client``, se construye el cliente a partir
        de la configuración (``settings``) y se valida la presencia del
        refresh token. El access token se obtiene de forma perezosa en la
        primera solicitud a Graph (``_ensure_access_token``), ya que el
        constructor es síncrono y la renovación es asíncrona.

        Args:
            http_client: cliente HTTP ya inicializado. Se inyecta principalmente
                para pruebas para evitar llamadas de red.
            client_id: ID de cliente de Azure AD. Si se omite se lee de
                ``OUTLOOK_CLIENT_ID``.
            client_secret: secreto de cliente. Si se omite se lee de
                ``OUTLOOK_CLIENT_SECRET``.
            refresh_token: refresh token de OAuth2. Si se omite se lee de
                ``OUTLOOK_REFRESH_TOKEN``.
            tenant_id: ID de inquilino de Azure AD (o ``"common"``). Si se
                omite se lee de ``OUTLOOK_TENANT_ID``.
        """
        self._owns_http = http_client is None
        self._access_token: str | None = None
        self._access_token_expires_at: datetime | None = None
        self._latest_delta_token: str | None = None

        self._client_id = client_id or settings.outlook_client_id
        self._client_secret = client_secret or settings.outlook_client_secret
        self._refresh_token = refresh_token or settings.outlook_refresh_token
        self._tenant_id = tenant_id or settings.outlook_tenant_id

        if http_client is not None:
            self._http: httpx.AsyncClient = http_client
        elif self._owns_http:
            if self._client_id is None or self._client_secret is None:
                raise ValueError(
                    "OUTLOOK_CLIENT_ID y OUTLOOK_CLIENT_SECRET deben estar configurados"
                )
            if not self._refresh_token:
                raise ValueError("OUTLOOK_REFRESH_TOKEN no está configurado")
            self._refresh_token = self._resolve_refresh_token()
            self._http = self._build_http_client()

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------

    @property
    def latest_delta_token(self) -> str | None:
        """Último token delta observado tras una sincronización."""
        return self._latest_delta_token

    async def sync_emails(self, since_delta_token: str | None = None) -> list[OutlookMessage]:
        """Sincroniza mensajes desde Microsoft Graph usando consultas delta.

        Usa ``GET /me/messages/delta`` con ``$deltatoken`` para obtener los
        cambios desde ``since_delta_token`` y sigue ``@odata.nextLink`` para
        paginar. Actualiza ``latest_delta_token`` con el valor más reciente
        observado (``@odata.deltaLink``) para que el llamador pueda persistirlo.

        Args:
            since_delta_token: token delta a partir del cual sincronizar. Si
                es ``None`` no hay punto de partida incremental y se devuelve
                una lista vacía.
        """
        if since_delta_token is None:
            return []

        messages: list[OutlookMessage] = []
        url = "/me/messages/delta"
        params: dict[str, Any] = {"$select": _MESSAGES_FIELDS}
        if since_delta_token:
            params["$deltatoken"] = since_delta_token

        while True:
            response = await self._request("GET", url, params=params)
            response.raise_for_status()
            data: dict[str, Any] = response.json()

            for item in data.get("value", []):
                messages.append(_parse_outlook_message(item))

            delta_link = data.get("@odata.deltaLink")
            if delta_link:
                token = self._extract_delta_token(delta_link)
                if token is not None:
                    self._latest_delta_token = token

            next_link = data.get("@odata.nextLink")
            if not next_link:
                break
            # nextLink es una URL absoluta que ya lleva sus propios parámetros.
            url = next_link
            params = None  # type: ignore[assignment]  # nextLink ya incluye sus parámetros

        return messages

    async def get_message(self, message_id: str) -> OutlookMessage:
        """Obtiene un único mensaje de Microsoft Graph por su ID."""
        response = await self._request("GET", f"/me/messages/{message_id}")
        response.raise_for_status()
        return _parse_outlook_message(response.json())

    # ------------------------------------------------------------------
    # Renovación del access token (OAuth2 refresh token grant)
    # ------------------------------------------------------------------

    async def _ensure_access_token(self) -> None:
        """Obtiene (y cachea) un access token mediante el refresh token.

        Si ya hay un access token en caché y no ha expirado no hace nada. De lo
        contrario llama a ``POST /oauth2/v2.0/token`` con
        ``grant_type=refresh_token``.
        """
        now = datetime.now(UTC)
        if (
            self._access_token
            and (self._access_token_expires_at is None or now < self._access_token_expires_at)
        ):
            return
        if not self._client_id or not self._client_secret:
            raise ValueError("OUTLOOK_CLIENT_ID y OUTLOOK_CLIENT_SECRET deben estar configurados")
        if not self._refresh_token:
            raise ValueError("OUTLOOK_REFRESH_TOKEN no está configurado")

        token_url = TOKEN_URL_TEMPLATE.format(tenant=self._tenant_id)
        data = {
            "client_id": self._client_id,
            "client_secret": self._client_secret,
            "refresh_token": self._refresh_token,
            "grant_type": "refresh_token",
            "scope": "Mail.Read offline_access",
        }
        response = await self._http.post(token_url, data=data)
        response.raise_for_status()
        token_data = response.json()
        self._access_token = token_data["access_token"]
        # Rotación del refresh token: Graph puede devolver un refresh_token nuevo.
        rotated_refresh_token = token_data.get("refresh_token")
        if rotated_refresh_token:
            self._refresh_token = rotated_refresh_token
        expires_in = int(token_data.get("expires_in", 3600) or 3600)
        self._access_token_expires_at = now + timedelta(seconds=expires_in) - timedelta(
            seconds=_TOKEN_REFRESH_BUFFER_SECONDS
        )

    # ------------------------------------------------------------------
    # Helpers internos
    # ------------------------------------------------------------------

    async def _request(
        self,
        method: str,
        url: str,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
    ) -> httpx.Response:
        """Efectúa una petición a Graph añadiendo el encabezado de autorización.

        ``url`` es una ruta relativa (p. ej. ``/me/messages/delta``) que se
        resuelve contra ``GRAPH_BASE_URL``. Los ``nextLink`` devueltos por
        Graph son URLs absolutas y se usan tal cual.

        Si Graph responde ``401`` (access token expirado), se renueva el token y
        se reintenta la petición una vez.
        """
        await self._ensure_access_token()
        response = await self._send_graph_request(method, url, params, data)
        if response.status_code == 401:
            # El access token expiró: forzar renovación y reintentar una vez.
            self._access_token = None
            self._access_token_expires_at = None
            await self._ensure_access_token()
            response = await self._send_graph_request(method, url, params, data)
        return response

    async def _send_graph_request(
        self,
        method: str,
        url: str,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
    ) -> httpx.Response:
        """Envía la petición HTTP a Graph con el access token actual."""
        if url.startswith("http://") or url.startswith("https://"):
            full_url = url
        else:
            full_url = f"{GRAPH_BASE_URL.rstrip('/')}{url}"
        headers = {"Authorization": f"Bearer {self._access_token}"}
        return await self._http.request(method, full_url, headers=headers, params=params, data=data)

    def _build_http_client(self) -> httpx.AsyncClient:
        """Construye el cliente HTTP base para llamar a Graph."""
        return httpx.AsyncClient(timeout=30.0)

    def _resolve_refresh_token(self) -> str:
        """Devuelve el refresh token, descifrado con Fernet si corresponde.

        El refresh token se considera "cifrado en reposo" cuando está
        configurada ``OUTLOOK_TOKEN_ENCRYPTION_KEY``. Nunca se registra en
        logs.
        """
        encrypted = self._refresh_token
        if not encrypted:
            raise ValueError("OUTLOOK_REFRESH_TOKEN no está configurado")
        encryption_key = settings.outlook_token_encryption_key
        if encryption_key:
            return _decrypt_token(encrypted, encryption_key)
        return encrypted

    @staticmethod
    def _extract_delta_token(delta_link: str) -> str | None:
        """Extrae el valor de ``$deltatoken`` de un ``@odata.deltaLink``."""
        try:
            parsed = urlparse(delta_link)
            query = parse_qs(parsed.query)
            tokens = query.get("$deltatoken")
            return tokens[0] if tokens else None
        except Exception:
            logger.debug("No se pudo extraer el token delta de %s", delta_link)
            return None


def _parse_outlook_message(resource: dict[str, Any]) -> OutlookMessage:
    """Convierte un recurso de Microsoft Graph en :class:`OutlookMessage`."""
    from_field = resource.get("from", {}) or {}
    email_address = from_field.get("emailAddress", {}) or {}
    sender = str(email_address.get("address", "") or "")

    received_raw = resource.get("receivedDateTime")
    received_date_time = _parse_outlook_date(received_raw) if received_raw else None

    body_field = resource.get("body", {}) or {}
    body_content = str(body_field.get("content", "") or "")

    return OutlookMessage(
        message_id=str(resource.get("id", "") or ""),
        sender=sender,
        subject=resource.get("subject"),
        body=body_content,
        received_date_time=received_date_time,
        internet_message_id=resource.get("internetMessageId"),
        authentication_results=resource.get("authenticationResults"),
    )


def _parse_outlook_date(value: str) -> datetime | None:
    """Convierte una fecha ISO 8601 de Graph (p. ej. ``...Z``) a datetime UTC.

    Devuelve ``None`` si el valor no se puede parsear, para que el llamador
    decida cómo manejar la entrada inválida en lugar de usar una fecha por
    defecto silenciosa.
    """
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)
    except (ValueError, TypeError):
        return None


def _decrypt_token(encrypted: str, key: str) -> str:
    """Descifra un token cifrado con Fernet.

    Lanza ``ValueError`` con un mensaje claro si la clave es inválida o el
    token no se puede descifrar (p. ej. clave equivocada o token corrupto).
    """
    try:
        fernet = Fernet(key.encode("utf-8"))
        return fernet.decrypt(encrypted.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError(
            "No se pudo descifrar OUTLOOK_REFRESH_TOKEN: la clave de cifrado "
            "no coincide o el token está corrupto."
        ) from exc
    except (ValueError, TypeError) as exc:
        raise ValueError(
            "No se pudo descifrar OUTLOOK_REFRESH_TOKEN: clave de cifrado inválida."
        ) from exc
