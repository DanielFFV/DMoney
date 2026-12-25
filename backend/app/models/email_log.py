"""Email Ingestion Log model - Log de ingesta de correos Gmail."""

from datetime import datetime

from sqlalchemy import (
    DateTime,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class EmailIngestionLog(Base):
    """Log de ingesta de correos para trazabilidad y auditoría."""

    __tablename__ = "email_ingestion_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Proveedor de correo: ``gmail`` o ``outlook``. Se infiere de qué columna
    # de identificador de mensaje está poblada (gmail_message_id para Gmail,
    # outlook_message_id para Outlook/Hotmail).
    provider: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # Identificadores de Gmail
    gmail_message_id: Mapped[str] = mapped_column(String(255), nullable=False)
    gmail_thread_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    history_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # Identificador de Outlook/Hotmail (Microsoft Graph) cuando el proveedor es outlook.
    outlook_message_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    # Remitente
    sender: Mapped[str] = mapped_column(String(255), nullable=False)
    sender_domain: Mapped[str] = mapped_column(String(100), nullable=False)
    # Validación SPF/DKIM/DMARC
    spf_pass: Mapped[bool | None] = mapped_column(nullable=True)
    dkim_pass: Mapped[bool | None] = mapped_column(nullable=True)
    dmarc_pass: Mapped[bool | None] = mapped_column(nullable=True)
    spf_dkim_dmarc_pass: Mapped[bool | None] = mapped_column(nullable=True)
    # Procesamiento
    parser_version: Mapped[str] = mapped_column(String(20), default="v1", nullable=False)
    llm_used: Mapped[bool] = mapped_column(default=False, nullable=False)
    llm_model: Mapped[str | None] = mapped_column(String(50), nullable=True)
    llm_tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Resultado
    validation_result: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # success, failed, queued, needs_review
    review_queue_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Entidad creada
    created_entity_type: Mapped[str | None] = mapped_column(
        String(30), nullable=True
    )  # income, expense, debt, investment, payslip, bill
    created_entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Metadatos
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        Index("ix_email_logs_sender_domain", "sender_domain"),
        Index("ix_email_logs_received", "received_at"),
        Index("ix_email_logs_validation", "validation_result"),
        Index("ix_email_logs_review_queue", "review_queue_id"),
        Index("ix_email_logs_content_hash", "content_hash"),
        # Unicidad por message_id para evitar duplicados
        Index("ix_email_logs_message_id", "gmail_message_id", unique=True),
    )
