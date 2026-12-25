"""Integración de Outlook/Hotmail mediante Microsoft Graph API (sólo lectura).

Expone :class:`OutlookClient`, :class:`OutlookMessage`.

La persistencia del token delta (``latest_delta_token``) tras cada
sincronización es responsabilidad del llamador, por ejemplo en
``email_ingestion_log``.
"""

from app.integrations.outlook.client import OutlookClient, OutlookMessage

__all__ = ["OutlookClient", "OutlookMessage"]
