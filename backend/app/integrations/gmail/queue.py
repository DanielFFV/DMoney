"""
Cola de correos para reprocesamiento con LLM (Sprint 4).

Cuando el parser determinista (Tarea 3.4) no logra extraer una transacción
de un correo, el mensaje se encola aquí para ser reintentado con LLM en el
Sprint 4. La cola es FIFO y vive en memoria; la persistencia de trazabilidad
se deja al modelo ``email_ingestion_log`` (Tarea 3.5).

Este módulo no llama a servicios externos ni usa credenciales.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True)
class QueuedEmail:
    """Un correo en cola esperando reprocesamiento con LLM."""

    gmail_message_id: str
    """Identificador del mensaje en Gmail."""
    content_hash: str
    """Hash SHA-256 del contenido normalizado (para deduplicación)."""
    sender: str
    """Dirección de correo del remitente."""
    reason: str
    """Motivo por el que se encoló (p. ej. 'parser determinista falló')."""
    queued_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    """Momento en que se encoló el mensaje."""


class EmailQueue:
    """Cola FIFO de correos que requieren LLM fallback.

    Attributes:
        _queue: cola interna de :class:`QueuedEmail`.
    """

    def __init__(self) -> None:
        self._queue: deque[QueuedEmail] = deque()

    # ------------------------------------------------------------------
    # Operaciones de la cola
    # ------------------------------------------------------------------

    def enqueue(
        self,
        gmail_message_id: str,
        content_hash: str,
        sender: str,
        reason: str,
    ) -> None:
        """Añade un correo al final de la cola."""
        self._queue.append(
            QueuedEmail(
                gmail_message_id=gmail_message_id,
                content_hash=content_hash,
                sender=sender,
                reason=reason,
            )
        )

    def dequeue(self) -> QueuedEmail | None:
        """Extrae y devuelve el siguiente correo de la cola, o ``None`` si está vacía."""
        if not self._queue:
            return None
        return self._queue.popleft()

    def is_empty(self) -> bool:
        """Devuelve ``True`` si la cola no tiene elementos."""
        return len(self._queue) == 0

    def __len__(self) -> int:
        """Devuelve el número de elementos en la cola."""
        return len(self._queue)

    def peek(self) -> QueuedEmail | None:
        """Devuelve el siguiente elemento sin extraerlo, o ``None`` si está vacía."""
        if not self._queue:
            return None
        return self._queue[0]
