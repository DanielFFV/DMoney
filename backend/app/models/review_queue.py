"""Cola de revisión humana para correos cuya extracción falló o requiere validación.

Consume las validaciones fallidas de la Tarea 4.1 (validador de extracción LLM)
y los correos que el parser determinista (Tarea 3.4) no logró extraer. Cada
ítem representa un correo que un humano debe revisar, corregir o desechar antes
de que se cree la transacción correspondiente.

El modelo se persiste con la misma base declarativa que ``email_ingestion_log``
(:mod:`app.models.email_log`), de modo que ambos pueden referenciarse
(``email_ingestion_log.review_queue_id`` apunta a esta tabla).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

# Acciones válidas que un revisor humano puede tomar al resolver un ítem.
RESOLVE_ACTION_APPROVED = "approved"
RESOLVE_ACTION_REJECTED = "rejected"
RESOLVE_ACTION_EDITED = "edited"

RESOLVE_ACTIONS = (
    RESOLVE_ACTION_APPROVED,
    RESOLVE_ACTION_REJECTED,
    RESOLVE_ACTION_EDITED,
)

# Motivos válidos por los que un correo llega a la cola de revisión.
REASON_PARSER_FAILED = "deterministic_parser_failed"
REASON_LLM_VALIDATION_FAILED = "llm_validation_failed"
REASON_MANUAL = "manual"

REVIEW_REASONS = (
    REASON_PARSER_FAILED,
    REASON_LLM_VALIDATION_FAILED,
    REASON_MANUAL,
)

# Estados del ciclo de vida de un ítem de revisión.
STATUS_PENDING = "pending"
STATUS_RESOLVED = "resolved"
STATUS_DISMISSED = "dismissed"

REVIEW_STATUSES = (
    STATUS_PENDING,
    STATUS_RESOLVED,
    STATUS_DISMISSED,
)


class ReviewQueueItem(Base):
    """Ítem de la cola de revisión humana.

    Atributos:
        gmail_message_id: identificador del mensaje de correo (único por ítem).
        content_hash: hash SHA-256 del contenido normalizado (deduplicación).
        sender: dirección de correo del remitente.
        sender_domain: dominio del remitente (para filtrar/auditar).
        reason: por qué el correo llegó a la cola (ver :data:`REVIEW_REASONS`).
        status: ciclo de vida (ver :data:`REVIEW_STATUSES`).
        validation_result: resultado de validación del email_log ("failed",
            "queued", ...) cuando proviene de la Tarea 4.1.
        error_message: detalle del error de extracción/validación.
        extracted_*: valores que el pipeline extrajo (para referencia del
            revisor; pueden ser None si el parser/LLM no produjo nada).
        resolved_*: cuándo, quién, cómo y con qué valores se resolvió el ítem.
    """

    __tablename__ = "review_queue"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    gmail_message_id: Mapped[str] = mapped_column(String(255), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    sender: Mapped[str] = mapped_column(String(255), nullable=False)
    sender_domain: Mapped[str | None] = mapped_column(String(100), nullable=True)
    reason: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default=STATUS_PENDING, nullable=False
    )
    validation_result: Mapped[str | None] = mapped_column(String(20), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Valores extraídos por el pipeline (referencia del revisor).
    extracted_comercio: Mapped[str | None] = mapped_column(String(255), nullable=True)
    extracted_monto_cop: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    extracted_fecha_hora: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    extracted_cuotas: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Resolución humana.
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    resolved_by: Mapped[int | None] = mapped_column(Integer, nullable=True)
    resolved_action: Mapped[str | None] = mapped_column(String(20), nullable=True)
    resolved_comercio: Mapped[str | None] = mapped_column(String(255), nullable=True)
    resolved_monto_cop: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    resolved_fecha_hora: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    resolved_cuotas: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        Index("ix_review_queue_status", "status"),
        Index("ix_review_queue_gmail_message_id", "gmail_message_id", unique=True),
        Index("ix_review_queue_created", "created_at"),
    )
