"""Bill model - Facturas y cuentas por pagar recurrentes."""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Bill(Base):
    """Modelo para facturas recurrentes (servicios, suscripciones, arriendos)."""

    __tablename__ = "bills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Información básica
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    provider: Mapped[str] = mapped_column(String(100), nullable=False)
    bill_type: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True
    )  # utilities, internet, phone, streaming, rent, insurance, other
    # Monto en COP como entero
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="COP", nullable=False)
    # Fechas
    billing_cycle_start: Mapped[date] = mapped_column(Date, nullable=False)
    billing_cycle_end: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    # Frecuencia
    frequency: Mapped[str] = mapped_column(
        String(20), default="monthly", nullable=False
    )  # weekly, biweekly, monthly, quarterly, yearly
    # Estado
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    is_paid: Mapped[bool] = mapped_column(default=False, nullable=False)
    paid_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    paid_amount: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    # Método de pago
    payment_method: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    auto_pay: Mapped[bool] = mapped_column(default=False, nullable=False)
    # Recordatorio
    reminder_days_before: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    reminder_sent: Mapped[bool] = mapped_column(default=False, nullable=False)
    # Archivo origen
    gmail_message_id: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, index=True
    )
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    # Metadatos
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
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
        Index("ix_bills_user_due", "user_id", "due_date"),
        Index("ix_bills_user_active", "user_id", "is_active"),
        Index("ix_bills_user_type", "user_id", "bill_type"),
    )
