"""Income model - Ingresos recurrentes y ocasionales."""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Income(Base):
    """Modelo para ingresos (sueldo, freelance, inversiones, etc.)."""

    __tablename__ = "incomes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Monto en COP como entero (sin centavos)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    # Para tasas de conversión si aplica (ej. USD->COP)
    exchange_rate: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 6), nullable=True
    )
    currency: Mapped[str] = mapped_column(String(3), default="COP", nullable=False)
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)  # salary, freelance, investment, other
    source: Mapped[str] = mapped_column(String(100), nullable=False)  # employer, client, platform
    is_recurring: Mapped[bool] = mapped_column(default=False, nullable=False)
    frequency: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True
    )  # weekly, biweekly, monthly, quarterly, yearly
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    expected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    gmail_message_id: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, index=True
    )
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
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
        Index("ix_incomes_user_received", "user_id", "received_at"),
        Index("ix_incomes_user_category", "user_id", "category"),
        UniqueConstraint(
            "user_id", "gmail_message_id", name="uq_incomes_gmail_message"
        ),
    )