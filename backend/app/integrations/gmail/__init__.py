"""Integración de Gmail (sólo lectura)."""

from app.integrations.gmail.client import GmailClient, GmailMessage, HistoryEntry

__all__ = ["GmailClient", "GmailMessage", "HistoryEntry"]
