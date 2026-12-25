"""Integración de Gmail (sólo lectura).

Expone :class:`GmailClient`, :class:`GmailMessage` y :class:`HistoryEntry`.

Nota de persistencia de historyId:
    El cliente expone ``latest_history_id`` tras cada sincronización, pero la
    persistencia real (por ejemplo, en ``email_ingestion_log``) es
    responsabilidad del llamador. El modelo/servicio ``email_ingestion_log``
    se implementará en la Tarea 3.5; hasta entonces el llamador debe guardar
    ``latest_history_id`` y usarlo como ``since_history_id`` en la próxima
    sincronización incremental.
"""

from app.integrations.gmail.client import GmailClient, GmailMessage, HistoryEntry

__all__ = ["GmailClient", "GmailMessage", "HistoryEntry"]
